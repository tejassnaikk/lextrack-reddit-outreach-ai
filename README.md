# HackVerse 2026 | RedditReach - LexTrack AI

**Company Track:** LexTrack AI
**Team Name:** Cltr Alt Elite
**Team Members:** Himanshu Jain, Sreya Reddy N, Tejas Naik, Alison March

---

##  Problem Statement

**Which company problem did you choose?**
LexTrack AI — Reddit Outreach Planner for niche dating apps.

**The problem in our own words:**
Niche dating apps (hiking, travel, trekking, nature, adventure) struggle to reach their exact target audience. Generic paid advertising is expensive and imprecise. Reddit has thousands of highly specific communities where the exact target users already gather — but manually identifying the right subreddits, understanding their rules and tone, and writing non-spammy posts for each one is time-consuming and error-prone. One wrong promotional post in the wrong subreddit gets removed and damages credibility permanently.

**Who is the end user?**
A startup founder or growth marketer at a niche dating app who wants to drive early organic user acquisition through Reddit but does not have the time or expertise to research hundreds of subreddits or craft community-appropriate posts for each one.

**Why is this problem important?**
Reddit is one of the highest-intent platforms for niche communities. A well-placed discussion post in the right subreddit can drive hundreds of signups organically at zero cost. The barrier is knowing exactly where to post and what to say — which requires understanding the community's tone, post format preferences, engagement patterns, and spam sensitivity. Getting this wrong wastes time and burns trust with potential users.

---

##  Why We Chose This Problem

We chose LexTrack AI because the problem sits at the intersection of NLP, recommendation systems, and real business utility. The challenge of matching a product description to relevant communities is a genuine semantic retrieval problem — keyword matching alone fails because a "hiking dating app" should match r/outdoors even if that subreddit never uses the word "dating."

What made this technically interesting:
- The dataset is intentionally misaligned (India/travel focused, not dating/hiking focused), which forced us to calibrate confidence thresholds to real score distributions rather than theoretical ones
- Building explainable recommendations — not just a ranked list, but a clear *why* for each subreddit — required layered feature engineering beyond similarity scores alone
- Spam prevention had to be built into the output layer and validated through automated evaluation across 5 test cases

---

##  Solution Overview

LexTrack AI is an end-to-end Reddit outreach planner that takes a niche dating app description as input and automatically identifies the 8 most relevant subreddits using a hybrid keyword + semantic ML pipeline. For each subreddit, the system provides a ranked relevance score, a data-driven explanation of why it was chosen, community-specific posting guidelines derived from real engagement signals, and 3 unique ready-to-post non-spammy post drafts tailored to each community's tone. The output is a structured JSON plan that a growth marketer can use the same day.

What makes it unique: every recommendation is fully explainable (matched keywords, similarity score, community signals), every post draft is unique per subreddit, and every posting guideline is derived from real dataset signals — nothing is hardcoded.

---

## Architecture & System Design

### End-to-End Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│                        USER INPUT                           │
│  App name · Description · Niche · Audience · Keywords       │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              kaggle_data.py — Data Layer                    │
│  • Load 5,057 Reddit posts from Kaggle CSV                  │
│  • Clean: fillna, min-length filter (≥ 20 chars)           │
│  • Build subreddit profiles with 6 extracted features       │
│  • Keyword filter: name hits (3× weight) + text hits        │
│  → Output: ~16 keyword-matched candidates                   │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              ranker.py — ML Ranking Layer                   │
│  • Sentence Transformers: all-MiniLM-L6-v2 (384-dim)       │
│  • Cosine similarity: product text vs subreddit profile     │
│  • Activity bonus: min(post_count / 50000, 0.10)           │
│  • Builds matched_keywords[] and why[] per subreddit        │
│  → Output: top 8 ranked subreddits with scores             │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              output_plan.py — Output Layer                  │
│  • calculate_confidence(): 3-signal scoring system          │
│  • derive_rule_notes(): data-driven from real signals       │
│  • spam_check(): flags promotional language in posts        │
│  • post_generator.py: 3 unique drafts per subreddit         │
│  → Output: posting_plan.json                                │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                        OUTPUT                               │
│  posting_plan.json · Streamlit dashboard · Download button  │
└─────────────────────────────────────────────────────────────┘
```

### Why This Architecture?

The 3-layer design separates concerns cleanly: the data layer handles loading and filtering, the ML layer handles ranking, and the output layer handles formatting and generation. The keyword filter runs first (milliseconds) to narrow 161 profiles to ~16 candidates before running the expensive embedding model — making the system fast without sacrificing quality.

### Trade-offs Considered

| Decision | Alternative | Why We Chose This |
|---|---|---|
| Keyword pre-filter before embeddings | Embed all 161 subreddits | 10× faster with minimal quality loss |
| Local Sentence Transformers | OpenAI Embeddings API | No API key, works offline, free |
| Activity bonus in scoring | Pure semantic score only | Breaks ties toward more active communities |
| JSON output | Database | Portable, immediately usable, no setup required |

---

## Data Handling & Preprocessing

**Dataset:** Kaggle Reddit Dataset — 5,057 posts across 1,421 unique subreddits

**Dataset Bias (Important Limitation):** The dataset is heavily India/travel focused. SoloTravel_India, Uttarakhand, and Dehradun are the most active subreddits. Semantic similarity scores naturally land in the 0.20–0.45 range rather than 0.50–0.90 — confidence thresholds were calibrated to this real distribution.

### Cleaning Steps

| Step | Action | Reason |
|---|---|---|
| Missing values | `fillna("")` on all text columns | Prevents crashes during text join |
| Short posts | Removed posts with `text < 20 chars` | Too little semantic signal |
| Subreddit names | Lowercased and stripped whitespace | Consistent matching across comparisons |
| Text columns | Merged `title + text + keyword` into one field | Richer embedding context per subreddit |
| min_posts filter | Kept subreddits with ≥ 5 posts | Avoids profiles with no signal |

### Feature Extraction

6 features extracted per subreddit profile:

| Feature | What It Captures | Used In |
|---|---|---|
| `post_count` | Community activity level | Confidence scoring, activity bonus |
| `avg_upvote_ratio` | How accepting the community is | rule_notes |
| `avg_comments` | Discussion vs passive upvoting style | rule_notes |
| `avg_score` | Quality bar for posts | rule_notes |
| `text_post_ratio` | Text vs image/link format preference | rule_notes |
| `combined_text` | Full semantic profile (up to 8,000 chars) | Embedding input to ranker |

### Key EDA Findings

- **Best day to post:** Tuesday (highest average score across dataset)
- **Best hour UTC:** 00:00 midnight (driven by India timezone users)
- **91% average upvote ratio** — communities in this dataset are generally accepting
- **Median score is 9, mean is 277** — a few viral posts heavily skew the average
- **Most subreddits have fewer than 30 posts** — profiles are shallow for many niches

---

## Modeling & AI Strategy

### Model Used
**Sentence Transformers — all-MiniLM-L6-v2**

A pre-trained transformer model that converts text into 384-dimensional semantic vectors. Trained on over 1 billion sentence pairs, it understands meaning not just keywords. Two sentences with the same meaning but different words will have high cosine similarity.

### Why This Model?

| Model | Why Considered | Decision |
|---|---|---|
| TF-IDF | Simple, fast, no dependencies | Keyword-only — "trail" ≠ "hiking" semantically |
| BM25 | Better keyword ranking than TF-IDF | Still lexical, misses semantic meaning |
| OpenAI Embeddings | Very high quality vectors | Requires paid API key — not viable offline |
| **all-MiniLM-L6-v2** | Free, fast, offline, semantic | ✅ Chosen |

**Key insight:** A hiking dating app should match r/outdoors even if that subreddit never uses the word "dating." Only semantic models can bridge this vocabulary gap.

### Hybrid Retrieval Strategy

```
Step 1 — Keyword filter (runs on all 161 profiles, milliseconds):
  Score = (subreddit name keyword hits × 3) + post text keyword hits
  → Narrows to ~16 relevant candidates

Step 2 — Semantic ranking (runs only on ~16 candidates):
  Encode product description → 384-dim vector
  Encode each candidate subreddit profile → 384-dim vector
  Cosine similarity → relevance score 0.0 to 1.0

Step 3 — Activity bonus:
  Final score = similarity + min(post_count / 50000, 0.10)
  → Breaks ties toward more active communities
```

### Confidence Scoring — 3 Signals

```
Signal 1 — Semantic similarity (calibrated to real dataset range 0.20–0.45):
  score ≥ 0.45 → +50 pts    (strong match for this dataset)
  score ≥ 0.30 → +35 pts    (good match)
  score ≥ 0.20 → +20 pts    (moderate match)
  score < 0.20 → +5 pts     (weak match)

Signal 2 — Keyword match strength:
  2+ keywords matched → +30 pts
  1 keyword matched   → +20 pts
  0 keywords matched  → +0 pts

Signal 3 — Community activity:
  ≥ 200 posts → +20 pts
  ≥ 80 posts  → +15 pts
  ≥ 30 posts  → +10 pts
  ≥ 5 posts   → +5 pts

FINAL:  HIGH ≥ 65 pts  |  MEDIUM ≥ 35 pts  |  LOW < 35 pts
```

### Spam Prevention

Every generated post body is checked against 14 known spam phrases:

```python
SPAM_PHRASES = [
    "buy now", "sign up", "click here", "download now",
    "limited time", "free trial", "discount", "promo code",
    "check out my app", "install now", "sign up at",
    "get it now", "available now", "launch offer"
]
```

Posts flagged are marked `risk: high/medium` and reported in evaluation output. Across all 5 evaluation test cases, 100% of generated posts passed the spam check.

### Limitations

| Limitation | Impact |
|---|---|
| Dataset is India/travel focused | Trekking/climbing keywords are sparse — scores are lower for mountain niches |
| Only 5,057 posts across 1,421 subs | Most subreddit profiles are shallow (fewer than 30 posts) |
| Posting time = dataset-wide average | Not subreddit-specific; real optimal times vary by community |
| Precision@8 judged by name matching | Misses semantically relevant subreddits with non-obvious names |

---

## Evaluation & Metrics

### Primary Metric: Precision@8

**What it measures:** Out of the 8 recommended subreddits, how many are truly relevant to the niche?

**Why chosen:** The problem asks for exactly 8 results. Precision@8 directly measures the quality of those 8 choices — the only output the user acts on.

**Pass threshold:** ≥ 50% (4 of 8 subreddits relevant)

**Limitation:** Relevance is judged by whether a theme keyword appears in the subreddit name. This can undercount genuinely relevant subreddits with non-obvious names. For example, r/garhwal is a Himalayan mountain region and genuinely relevant for a trekking app, but its name does not contain "mountain" or "trek" so it is marked not relevant by the metric.

### Additional Quality Checks

| Check | What It Measures | Result Across All Tests |
|---|---|---|
| Spam Safety | % of 24 generated posts that pass spam_check() | 100% |
| Post Uniqueness | % of post titles unique across 24 drafts | 46–100% |
| Completeness | Output has exactly 8 subreddits × 3 posts = 24 | ✅ All 5 tests |

### 5 Test Cases & Results

| Test | App | Niche | Precision@8 | Spam Safety | Completeness | Status |
|---|---|---|---|---|---|---|
| 1 | TrailMatch | Hiking | 62% (5/8) | 100% | ✅ | ✅ PASS |
| 2 | TravelDate | Travel | 50% (4/8) | 100% | ✅ | ✅ PASS |
| 3 | PeakLove | Trekking | 38% (3/8) | 100% | ✅ | ❌ REVIEW |
| 4 | NatureMate | Nature | 75% (6/8) | 100% | ✅ | ✅ PASS |
| 5 | AdventureLink | Adventure | 50% (4/8) | 100% | ✅ | ✅ PASS |
| | **Average** | | **55%** | **100%** | **5/5** | **4/5 PASS** |

**Why Test 3 scores lower:** Keywords like "trekking", "climbing", and "peaks" are sparse in this India/travel dataset. The system returns geographically relevant subreddits like r/garhwal (Himalayan region) which are trekking-adjacent but their names do not match the evaluation themes. This is a documented dataset limitation — the system is finding reasonable results but the metric cannot measure them correctly.

### Evaluation Visualization
The Streamlit app includes a live Precision@8 bar chart in the **Evaluation tab** — green bars indicate PASS, red bars indicate REVIEW, with a dashed pass threshold line at 50%.

---

## Business Impact & Actionability

### What a Growth Marketer Gets

Running the pipeline for any niche dating app produces `outputs/posting_plan.json` with:

- **8 ranked subreddits** — ordered by relevance score with full explanation of why each was chosen
- **Matched keywords** — exact keywords that triggered each recommendation
- **Confidence level** — HIGH / MEDIUM / LOW based on 3 real data signals
- **Best posting time** — derived from dataset engagement patterns
- **Posting cadence** — how frequently to post based on community size
- **Data-driven rule notes** — community-specific guidelines derived from real upvote ratio, post format preference, and comment volume signals
- **3 ready-to-post drafts per subreddit** — question post, discussion post, resource share — each unique to that community

### Can This Be Used Tomorrow?

Yes. A growth marketer can:
1. Run `python pipeline.py` with their app details
2. Open `outputs/posting_plan.json`
3. Pick the HIGH or MEDIUM confidence subreddits
4. Copy the post drafts, lightly personalize them
5. Post according to the recommended cadence

### Real-World Limitations

- Subreddit rules change — always verify at `reddit.com/r/{name}/about/rules` before posting
- Dataset is from 2025 — some subreddits may have changed significantly
- Post drafts are templates — they work best with light personalization
- The system recommends where and what to post but actual account karma and post history affect reception on Reddit

---

## Tech Stack

| Category | Tools |
|---|---|
| **Language** | Python 3.9+ |
| **ML / NLP** | Sentence Transformers (all-MiniLM-L6-v2), scikit-learn (cosine similarity) |
| **Data** | pandas, Kaggle Reddit CSV dataset |
| **Frontend** | Streamlit, Plotly |
| **Output** | JSON |
| **Evaluation** | Custom Precision@8 evaluator (5 test cases) |

---

## How to Run the Project

### Clone Repository
```bash
git clone https://github.com/SreyaReddyN/lextrack-reddit-outreach-ai.git
cd lextrack-reddit-outreach-ai
```

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Streamlit App
```bash
streamlit run app.py
```

### Run Pipeline Directly
```bash
python pipeline.py
# Output saved to outputs/posting_plan.json
```

### Run Evaluation
```bash
python evaluator.py
# Results saved to outputs/evaluation_results.json
```

> **Note:** First run downloads the Sentence Transformers model (~80MB). Subsequent runs use the cached model and are fast.

---

## Repository Structure

```
RedditReach-LexTrackAI/
│
├── data/
│   └── reddit_dataset.csv          # Kaggle Reddit dataset (5,057 posts)
│
├── outputs/
│   ├── posting_plan.json           # Auto-generated outreach plan
│   └── evaluation_results.json     # Auto-generated evaluation results
│
├── app.py                          # Streamlit dashboard (4 tabs)
├── pipeline.py                     # Main pipeline runner
├── kaggle_data.py                  # Data loading, cleaning, profiling
├── ranker.py                       # Sentence Transformers ML ranking
├── output_plan.py                  # Output builder, confidence scoring
├── post_generator.py               # Post draft generation (3 per subreddit)
├── scheduler.py                    # Posting time, cadence, spam check
├── evaluator.py                    # 5 test cases, Precision@8 + 3 checks
├── requirements.txt
└── README.md
```

---

## Alignment with HackVerse Rubric

| Rubric Section | Points | How We Satisfy It |
|---|---|---|
| **Problem Understanding** | 10 | Sections 1–2: clear business framing, defined end user, measurable success, documented assumptions |
| **Data & System Design** | 15 | Sections 4–5: full pipeline diagram, 6 extracted features, cleaning steps table, EDA findings shown in Streamlit Tab 2 |
| **Technical Depth** | 20 | Section 6: 3-layer hybrid pipeline, explainable why[] field per subreddit, spam prevention logic, 3-signal confidence scoring |
| **Modeling Strategy** | 20 | Section 6: model comparison table, technical explanation of Sentence Transformers, hybrid keyword + semantic approach, alternatives considered with reasoning |
| **Evaluation** | 15 | Section 7: 5 test cases, Precision@8 with justification and limitations, 3 additional checks, live bar chart visualization in Streamlit |
| **Business Actionability** | 10 | Section 8: complete posting plan output, step-by-step usage instructions, real-world limitations documented |
| **Visualization & UX** | 5 | Streamlit app with 4 tabs: Outreach Planner, Dataset EDA, Evaluation, Architecture — interactive Plotly charts throughout |
| **Demo & Communication** | 5 | Live Streamlit demo, pipeline runs in real time, JSON download button for output |

---

## Compliance Statement

We confirm that this project was developed during HackVerse 2026. We used only permitted datasets and tools. No private code sharing occurred between teams. All work is original.

---

## Future Improvements

- Replace dataset-average posting times with subreddit-specific optimal times calculated from `created_utc` and `score` signals already in the dataset
- Add a blocklist for clearly irrelevant subreddit categories (gaming, finance, cricket) to eliminate false positives like r/androidgaming appearing in adventure app results
- Expand dataset coverage to include more niche hobby subreddits for better precision on non-travel niches like trekking and climbing
- Add post performance tracking — log which drafts were used and measure actual Reddit engagement to create a feedback loop
