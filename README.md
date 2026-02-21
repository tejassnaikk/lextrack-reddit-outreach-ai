# lextrack-reddit-outreach-ai

🚀 HackVerse 2026 | Lextrack AI Reddit Outreach

**Company Track:** Lextrack AI
**Team Name:** CTRL ALT ELITE
**Team Members:**  Sreya Reddy N, Tejas Prakash Naik, Himanshu Jain, Alison March

---

## 1️⃣ Problem Statement

**Which company problem did you choose?**
Reddit Outreach Automation — helping early-stage product teams identify the right subreddit communities and generate non-spammy, community-appropriate post drafts to grow organic traction.

**Restated in our own words:**
Founders and marketers waste hours manually browsing Reddit to find relevant communities, and often post generic promotional content that gets removed or downvoted. The challenge is to intelligently surface the right subreddits and generate posts that genuinely fit those communities.

**Who is the end user?**
Early-stage startup founders, product marketers, and growth hackers who want to build Reddit presence for niche products without being flagged as spam.

**Why is this problem important?**
Reddit is one of the highest-trust platforms for peer recommendations, but it's extremely hostile to obvious self-promotion. Getting this right — identifying genuinely relevant communities and crafting posts that add real value — can unlock a meaningful growth channel that most startups fail to use effectively.

---

## 2️⃣ Why We Chose This Problem

We selected this track because it combines multiple AI challenges in one pipeline: semantic search, text ranking, community analysis, and conditional content generation. The technical challenge of ranking subreddits by meaning (not just keyword matching) using sentence embeddings, then generating posts tailored to each community's engagement style, made this a compelling and practical problem to solve.

---

## 3️⃣ Solution Overview

LexTrack AI Reddit Outreach Planner is a fully automated pipeline that takes a product description as input and outputs a ranked list of 8 relevant subreddits plus 24 ready-to-post content drafts (3 per subreddit).

The system uses a Kaggle Reddit dataset to build subreddit profiles, applies semantic similarity via Sentence Transformers to rank communities by relevance, and generates community-tailored posts using subreddit-specific context angles. It also produces data-driven posting guidance (best times, cadence, rule notes) derived from dataset signals like upvote ratio, comment volume, and text post ratio. The Streamlit UI allows any product to be analyzed end-to-end in minutes.

---

## 4️⃣ Architecture & System Design

```
User Input (Product Name, Description, Niche, Audience, Keywords)
        ↓
[kaggle_data.py] — Load & preprocess Reddit dataset
        ↓
[kaggle_data.py] — Build subreddit profiles (post_count, text, engagement signals)
        ↓
[kaggle_data.py] — Keyword filter → shortlist up to 300 candidate subreddits
        ↓
[ranker.py] — Batch encode candidates via Sentence Transformers (all-MiniLM-L6-v2)
        ↓
[ranker.py] — Cosine similarity + activity bonus → rank and return Top 8
        ↓
[output_plan.py] — Generate rule_notes from dataset signals (upvote ratio, comments, score)
        ↓
[post_generator.py] — Generate 3 unique post drafts per subreddit (community-tailored)
        ↓
[scheduler.py] — Recommend posting time, cadence, and confidence score
        ↓
Structured JSON Output + Streamlit Dashboard (app.py)
        ↓
[evaluator.py] — Precision@8, Spam Safety, Uniqueness, Completeness checks
```

**Why this architecture?**
The keyword pre-filter reduces the embedding workload from thousands of subreddits to ~300 candidates before the expensive semantic step runs. This keeps latency manageable without sacrificing recall for clearly relevant communities.

**Trade-offs considered:**
- Using a local embedding model (all-MiniLM-L6-v2) avoids API costs but limits context length
- Kaggle dataset gives offline reproducibility but lacks real-time Reddit data
- Rule notes are derived from dataset signals rather than live Reddit API calls for simplicity and rate limit safety

---

## 5️⃣ Data Handling & Preprocessing

**Dataset used:**
A Kaggle Reddit dataset (`data/reddit_dataset.csv`) containing historical Reddit posts across multiple subreddits with fields including subreddit name, post title, body/selftext, score, upvote ratio, and comment count.

**Cleaning steps (`kaggle_data.py`):**
- Auto-detects subreddit column (`subreddit`, `subreddit_name`, or `sub`)
- Auto-detects and combines all available text columns (`title`, `body`, `selftext`, `text`, `comment`, `comments`, `content`)
- Fills NaN values before combining to avoid `"nan"` strings in text
- Normalizes whitespace with regex
- Drops rows with missing subreddit or text
- Filters out rows with fewer than 20 characters of text

**Feature engineering:**
- Each subreddit profile aggregates: `post_count`, combined `text` (capped at 8,000 chars), `avg_upvote_ratio`, `avg_comments`, `avg_score`, `text_post_ratio`
- Subreddits with fewer than 5 posts are excluded to avoid noise

**Limitations:**
- Dataset may not cover all relevant subreddits
- Timestamps are unreliable so posting time recommendations use activity-based heuristics
- Subreddit rules are not in the dataset — users must verify before real posting

---

## 6️⃣ Modeling & AI Strategy

**Model used:** `all-MiniLM-L6-v2` via the `sentence-transformers` library

**Why chosen:**
- Lightweight (80MB), runs locally with no API key required
- Produces strong semantic embeddings for short-to-medium text
- Optimised for cosine similarity tasks — exactly what subreddit ranking requires
- Fast enough for batch encoding 300 candidates in seconds

**How it works:**
1. The product description, niche, audience, and keywords are concatenated into a single product text string
2. All candidate subreddit profiles (combined historical post text) are batch-encoded in a single `MODEL.encode()` call
3. Cosine similarity is computed between the product vector and each subreddit vector
4. A small activity bonus (capped at 0.10) is added based on post count, so more active communities rank slightly higher when similarity scores are close
5. Results are sorted and the top 8 returned with matched keywords, similarity score, and why-reasons

**Alternatives considered:**
- TF-IDF: faster but purely lexical, misses semantic meaning (e.g. "trails" wouldn't match "hiking")
- OpenAI embeddings: higher quality but requires API key and adds cost/latency
- Reddit API live search: real-time but rate-limited and requires OAuth setup

**Ranking/scoring mechanism:**
```
final_score = cosine_similarity(product_vec, subreddit_vec) + min(post_count / 50000, 0.10)
```

---

## 7️⃣ Evaluation & Metrics

**Run the evaluator:**
```bash
python evaluator.py
```

**4 checks run per test case:**

| Check | Metric | Pass Threshold |
|---|---|---|
| 1 — Subreddit Relevance | Precision@8 | ≥ 50% |
| 2 — Post Quality | Spam Safety Score | ≥ 80% posts pass |
| 3 — Content Diversity | Post Uniqueness Rate | ≥ 70% unique titles |
| 4 — Output Integrity | Completeness (8 subs × 3 posts = 24) | Exactly 24 posts |

**5 test cases:**

| # | App | Niche |
|---|---|---|
| 1 | TrailMatch | Hiking |
| 2 | TravelDate | Solo Travel |
| 3 | PeakLove | Mountain Trekking |
| 4 | NatureMate | Wildlife & Nature |
| 5 | AdventureLink | Adventure Sports |

**Metric justification:**
- **Precision@8** — The system returns exactly 8 subreddits by design, so measuring quality of those 8 directly maps to real-world utility
- **Spam Safety** — Reddit's spam filters and community moderators make post quality a hard requirement, not a nice-to-have
- **Uniqueness** — Identical posts across subreddits would be immediately flagged as spam by Reddit's cross-post detection
- **Completeness** — A partial output (fewer than 24 posts or 8 subreddits) is a failed pipeline run

**Limitation:**
Precision@8 checks subreddit name substrings against expected theme keywords. A subreddit like `r/ottawa` could be genuinely relevant (active outdoor community) but fail the check because its name doesn't contain "hik" or "outdoor". This means scores may undercount true relevance.

---

## 8️⃣ Business Impact & Actionability

**How this helps decision-makers:**
A founder can enter their product in under 60 seconds and receive a prioritised list of Reddit communities ranked by semantic fit, with data-backed guidance on when to post, how often, what format the community prefers, and how likely each post is to succeed — all without needing a Reddit account, browsing manually, or hiring a community manager.

**Actions that can be taken directly from output:**
- Post the generated drafts verbatim or use them as a starting point
- Use `best_post_time` and `posting_cadence` to schedule posts
- Use `rule_notes` to adapt tone and format per community
- Use `confidence` score to prioritise which subreddits to test first
- Use `matched_keywords` and `why` to understand why each subreddit was chosen

**Real-world usability:**
The Streamlit UI requires no technical knowledge. A non-technical founder can configure their product, generate the plan, and act on the output immediately.

**Limitations:**
- Subreddit coverage is limited to what's in the Kaggle dataset — niche or new subreddits may be missed
- Posting time recommendations are heuristic-based, not derived from real timestamp data
- Subreddit rules must still be verified manually before posting
- The system does not post to Reddit automatically — it is a planning and drafting tool

---

## 9️⃣ Tech Stack

| Layer | Tool |
|---|---|
| **Language** | Python 3.10+ |
| **UI** | Streamlit |
| **Embeddings** | sentence-transformers (`all-MiniLM-L6-v2`) |
| **Similarity** | scikit-learn (`cosine_similarity`) |
| **Data** | pandas, numpy |
| **Visualisation** | plotly |
| **Config** | python-dotenv |
| **Dataset** | Kaggle Reddit CSV |

---

## 🔟 How to Run the Project

**Clone Repository**
```bash
git clone https://github.com/SreyaReddyN/lextrack-reddit-outreach-ai.git
cd lextrack-reddit-outreach-ai
```

**Install Dependencies**
```bash
pip install -r requirements.txt
```

**Add Dataset**
Download a Reddit dataset from Kaggle and place it at:
```
data/reddit_dataset.csv
```
The dataset must contain a subreddit column and at least one text column (title, body, selftext, etc.).

**Run Streamlit App**
```bash
streamlit run app.py
```

**Run Pipeline Directly (CLI)**
```bash
python pipeline.py
```
Output is saved to `outputs/posting_plan.json`

**Run Evaluator**
```bash
python evaluator.py
```
Results saved to `outputs/evaluation_results.json`

---

## 1️⃣1️⃣ Repository Structure

```
lextrack-reddit-outreach-ai/
│
├── data/
│   └── reddit_dataset.csv        # Kaggle Reddit dataset (not included in repo)
│
├── outputs/
│   ├── posting_plan.json         # Generated outreach plan
│   └── evaluation_results.json   # Evaluator output
│
├── app.py                        # Streamlit UI
├── pipeline.py                   # Main pipeline orchestrator
├── kaggle_data.py                # Data loading and subreddit profiling
├── ranker.py                     # Semantic similarity ranking
├── post_generator.py             # Post draft generation
├── output_plan.py                # Output assembly
├── scheduler.py                  # Posting time, cadence, confidence, spam check
├── evaluator.py                  # Evaluation framework (4 checks, 5 test cases)
├── requirements.txt
└── README.md
```

---

## 1️⃣2️⃣ Alignment with HackVerse Rubric

| Rubric Section | How We Address It |
|---|---|
| **Problem Understanding** | Clear restatement of the Reddit outreach problem with identified end user and business impact |
| **Data & System Design** | Kaggle dataset with full preprocessing pipeline, subreddit profiling, and keyword pre-filtering |
| **Technical Depth** | Sentence Transformer embeddings, cosine similarity ranking, batch encoding, multi-signal scoring |
| **Modeling Strategy** | `all-MiniLM-L6-v2` chosen for speed + quality; activity bonus prevents low-engagement subreddits from ranking highly on similarity alone |
| **Evaluation** | 4-check evaluator across 5 test cases: Precision@8, Spam Safety, Post Uniqueness, Completeness |
| **Business Actionability** | Output is immediately usable: ranked subreddits, post drafts, timing guidance, confidence scores |
| **Visualization** | Streamlit UI renders full JSON plan interactively; plotly available for evaluation charts |
| **Innovation** | Community-tailored post generation using subreddit-specific angle mapping; rule notes derived entirely from dataset signals rather than hardcoded advice |

---

## 📜 Compliance Statement

We confirm that this project was developed during HackVerse 2026. We used only permitted datasets and tools. No private code sharing occurred between teams. All work is original.