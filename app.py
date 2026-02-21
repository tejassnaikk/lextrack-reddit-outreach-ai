import streamlit as st
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pipeline import run_product

st.set_page_config(page_title="LexTrack AI – Reddit Outreach Planner", layout="wide", page_icon="🎯")

st.markdown("""
<style>
.confidence-high   { color: #00c9a7; font-weight: bold; }
.confidence-medium { color: #f7b731; font-weight: bold; }
.confidence-low    { color: #fc5c65; font-weight: bold; }
.post-card { background:#1a1d2e; border-left:4px solid #6c63ff; border-radius:8px; padding:14px; margin-bottom:12px; }
.post-card-discussion { border-left-color:#00c9a7; }
.post-card-resource   { border-left-color:#f7b731; }
</style>
""", unsafe_allow_html=True)

st.title("LexTrack AI — Reddit Outreach Planner")
st.caption("AI-powered subreddit discovery & post generation | Kaggle Reddit dataset · Sentence Transformers · Hybrid ranking")

if "products"     not in st.session_state: st.session_state.products     = []
if "selected_idx" not in st.session_state: st.session_state.selected_idx = None
if "last_plan"    not in st.session_state: st.session_state.last_plan    = None


st.sidebar.header("➕ Add a Dating App")
with st.sidebar.form("add_product_form"):
    name         = st.text_input("App name",             value="TrailMatch")
    description  = st.text_area("Description",           value="A niche dating app for hikers to find romantic partners who love outdoor adventures.")
    niche        = st.text_input("Niche",                value="hiking")
    audience     = st.text_input("Target audience",      value="Adults 20–35 who hike regularly")
    keywords_raw = st.text_input("Keywords (comma-sep)", value="hiking,outdoors,dating,relationships")
    top_n        = st.slider("Top N subreddits", 3, 15, 8)
    add_clicked  = st.form_submit_button("➕ Add App")

if add_clicked:
    kws = [k.strip() for k in keywords_raw.split(",") if k.strip()]
    product = {"name":name.strip(),"description":description.strip(),
                "niche":niche.strip(),"audience":audience.strip(),"keywords":kws}
    st.session_state.products.append(product)
    st.session_state.selected_idx = len(st.session_state.products) - 1
    st.sidebar.success(f"Added: {product['name']}")

# ── Tabs ───────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["🚀 Outreach Planner","📊 Dataset EDA","🧪 Evaluation","🏗️ Architecture"])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — OUTREACH PLANNER
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    if not st.session_state.products:
        st.info("Add a dating app in the left sidebar to begin.")
        st.stop()

    product_names = [p["name"] for p in st.session_state.products]
    idx = st.session_state.selected_idx or 0
    selected_name    = st.selectbox("Select app", product_names, index=idx)
    selected_product = next(p for p in st.session_state.products if p["name"] == selected_name)

    c1, c2 = st.columns([2,1])
    with c1:
        st.markdown("**Product details**"); st.json(selected_product)
    with c2:
        st.markdown("**Actions**")
        run_clicked   = st.button("Generate Outreach Plan", type="primary", use_container_width=True)
        clear_clicked = st.button("Clear All Apps", use_container_width=True)

    if clear_clicked:
        st.session_state.products = []; st.session_state.last_plan = None; st.rerun()

    if run_clicked:
        with st.spinner("Running pipeline… (first run downloads embedding model ~80MB)"):
            plan = run_product(selected_product, top_n=top_n)
            st.session_state.last_plan = plan
        st.success("Outreach plan generated!")

    plan = st.session_state.last_plan
    if plan is None: st.stop()

    subs   = plan["recommended_subreddits"]
    drafts = plan["post_drafts"]

    # Metrics row
    st.markdown("---")
    m1,m2,m3,m4 = st.columns(4)
    m1.metric("Subreddits Found", len(subs))
    m2.metric("Posts Generated",  len(drafts))
    m3.metric("High-Confidence",  sum(1 for s in subs if s.get("confidence")=="high"))
    m4.metric("Keywords Matched", len(selected_product["keywords"]))

    # Relevance score bar chart
    st.subheader(" Subreddit Relevance Scores")
    color_map = {"high":"#00c9a7","medium":"#f7b731","low":"#fc5c65"}
    fig = go.Figure(go.Bar(
        x=[s["score"] for s in subs], y=[s["name"] for s in subs], orientation="h",
        marker_color=[color_map.get(s.get("confidence","low"),"#fc5c65") for s in subs],
        text=[f'{s["score"]:.3f}' for s in subs], textposition="outside"
    ))
    fig.update_layout(height=40*len(subs)+100, xaxis_title="Relevance Score",
                      plot_bgcolor="#0f1117", paper_bgcolor="#0f1117",
                      font=dict(color="#c0c8e0"), yaxis=dict(autorange="reversed"),
                      xaxis=dict(range=[0, max(s["score"] for s in subs)*1.25]),
                      margin=dict(l=10,r=80,t=20,b=40))
    st.plotly_chart(fig, use_container_width=True)

    ca, cb = st.columns(2)
    with ca:
        conf_vals   = [s.get("confidence","low") for s in subs]
        conf_counts = pd.Series(conf_vals).value_counts()
        fig2 = px.pie(values=conf_counts.values, names=conf_counts.index,
                      title="Confidence Distribution", hole=0.4,
                      color=conf_counts.index, color_discrete_map=color_map)
        fig2.update_layout(paper_bgcolor="#0f1117", font=dict(color="#c0c8e0"))
        st.plotly_chart(fig2, use_container_width=True)
    with cb:
        fig3 = go.Figure(go.Bar(
            x=[s["name"] for s in subs],
            y=[len(s.get("matched_keywords",[])) for s in subs],
            marker_color="#6c63ff",
            text=[len(s.get("matched_keywords",[])) for s in subs], textposition="outside"
        ))
        fig3.update_layout(title="Keywords Matched per Subreddit",
                           plot_bgcolor="#0f1117", paper_bgcolor="#0f1117",
                           font=dict(color="#c0c8e0"), xaxis=dict(tickangle=-30),
                           yaxis_title="# Keywords", margin=dict(t=40,b=80))
        st.plotly_chart(fig3, use_container_width=True)

    # Ranked subreddit cards
    st.subheader("Ranked Subreddits")
    for sub in subs:
        conf  = sub.get("confidence","low")
        emoji = "🟢" if conf=="high" else ("🟡" if conf=="medium" else "🔴")
        with st.expander(f"#{sub['rank']} {sub['name']}  |  Score: {sub['score']}  |  {emoji} {conf.upper()}"):
            cc1, cc2 = st.columns(2)
            with cc1:
                st.markdown("**Why selected:**")
                for w in sub.get("why",[]): st.markdown(f"- {w}")
                st.markdown(f"**Matched keywords:** `{'`, `'.join(sub.get('matched_keywords',[])) or 'none'}`")
            with cc2:
                st.markdown(f"**Best time:** {sub.get('best_post_time','')}")
                st.markdown(f"**Cadence:** {sub.get('posting_cadence','')}")
                st.markdown("**Rule notes:**")
                for r in sub.get("rule_notes",[]): st.markdown(f"- {r}")

    # Post drafts — formatted cards
    st.subheader("Generated Post Drafts")
    from itertools import groupby
    type_emoji = {"question_post":"🔵","discussion_post":"🟢","resource_share":"🟡"}
    for subreddit, group in groupby(sorted(drafts, key=lambda x: x["subreddit"]), key=lambda x: x["subreddit"]):
        with st.expander(f" Posts for {subreddit}"):
            for post in group:
                ptype = post.get("post_type","")
                st.markdown(f"**{type_emoji.get(ptype,'📄')} {ptype.replace('_',' ').title()}**")
                st.markdown(f"**Title:** {post.get('title','')}")
                st.text_area("Body", post.get("body",""), height=160,
                             key=f"{subreddit}_{ptype}", label_visibility="collapsed")
                st.divider()

    st.download_button("Download Full JSON Plan",
                       data=json.dumps(plan, indent=2),
                       file_name=f"{selected_product['name']}_posting_plan.json",
                       mime="application/json")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — DATASET EDA
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("📊 Kaggle Reddit Dataset — Exploratory Data Analysis")
    st.caption("5,057 posts · 1,421 unique subreddits · Oct–Nov 2025")

    @st.cache_data
    def load_eda():
        df = pd.read_csv("data/reddit_dataset.csv")
        df["subreddit"] = df["subreddit"].astype(str).str.lower().str.strip()
        df["datetime"]  = pd.to_datetime(df["created_utc"], unit="s")
        df["hour"]      = df["datetime"].dt.hour
        df["day"]       = df["datetime"].dt.day_name()
        return df

    try:
        df = load_eda()

        e1,e2,e3,e4,e5 = st.columns(5)
        e1.metric("Total Posts",        f"{len(df):,}")
        e2.metric("Unique Subreddits",  f"{df['subreddit'].nunique():,}")
        e3.metric("Avg Score",          f"{df['score'].mean():.0f}")
        e4.metric("Avg Upvote Ratio",   f"{df['upvote_ratio'].mean():.1%}")
        e5.metric("Avg Comments",       f"{df['num_comments'].mean():.1f}")

        col1, col2 = st.columns(2)
        with col1:
            top_subs = df.groupby("subreddit").size().sort_values(ascending=False).head(15)
            fig = px.bar(x=top_subs.values, y=top_subs.index, orientation="h",
                         title="Top 15 Subreddits by Post Count",
                         color=top_subs.values, color_continuous_scale="Blues",
                         labels={"x":"Posts","y":""})
            fig.update_layout(plot_bgcolor="#0f1117", paper_bgcolor="#0f1117",
                              font=dict(color="#c0c8e0"), coloraxis_showscale=False,
                              yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            day_order  = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
            day_scores = df.groupby("day")["score"].mean().reindex(day_order)
            fig2 = px.bar(x=day_scores.index, y=day_scores.values,
                          title="📅 Avg Post Score by Day (Best Posting Days)",
                          color=day_scores.values, color_continuous_scale="Greens",
                          labels={"x":"Day","y":"Avg Score"})
            fig2.update_layout(plot_bgcolor="#0f1117", paper_bgcolor="#0f1117",
                               font=dict(color="#c0c8e0"), coloraxis_showscale=False)
            st.plotly_chart(fig2, use_container_width=True)

        col3, col4 = st.columns(2)
        with col3:
            hour_scores = df.groupby("hour")["score"].mean()
            fig3 = px.line(x=hour_scores.index, y=hour_scores.values,
                           title="Avg Post Score by Hour UTC (Best Posting Times)",
                           labels={"x":"Hour (UTC)","y":"Avg Score"}, markers=True)
            fig3.update_traces(line_color="#6c63ff", marker_color="#6c63ff")
            fig3.update_layout(plot_bgcolor="#0f1117", paper_bgcolor="#0f1117",
                               font=dict(color="#c0c8e0"))
            st.plotly_chart(fig3, use_container_width=True)

        with col4:
            fig4 = px.histogram(df, x="upvote_ratio", nbins=30,
                                title="Upvote Ratio Distribution",
                                color_discrete_sequence=["#00c9a7"],
                                labels={"upvote_ratio":"Upvote Ratio"})
            fig4.update_layout(plot_bgcolor="#0f1117", paper_bgcolor="#0f1117",
                               font=dict(color="#c0c8e0"))
            st.plotly_chart(fig4, use_container_width=True)

        st.markdown("### 🧹 Data Cleaning Steps Applied")
        st.markdown("""
| Step | Action | Reason |
|---|---|---|
| Missing values | `fillna("")` on text columns | Prevents crashes during text join |
| Short posts | Removed `text < 20 chars` | Too little semantic signal |
| Subreddit names | Lowercased + stripped | Consistent matching |
| Text columns | Merged `title + text + keyword` | Richer embedding context |
| min_posts filter | Kept subreddits with ≥ 5 posts | Avoids profiles with no signal |
| Numeric signals | Extracted `upvote_ratio`, `num_comments`, `avg_score`, `text_post_ratio` | Used in rule_notes + confidence scoring |
        """)

        st.markdown("### Key EDA Findings")
        best_day  = day_scores.idxmax()
        best_hour = int(hour_scores.idxmax())
        st.markdown(f"""
- **Best day to post:** {best_day} (highest avg score: {day_scores.max():.0f})
- **Best hour (UTC):** {best_hour}:00 (avg score: {hour_scores.max():.0f})
- **Dataset is India/travel focused** — SoloTravel_India, Uttarakhand, Dehradun dominate
- **91% average upvote ratio** — Reddit communities in this dataset are generally accepting
- **Median score is only 9** (mean is 277) — a few viral posts skew the average heavily
- **Most subreddits have < 30 posts** — dataset is shallow for many niches
        """)
    except FileNotFoundError:
        st.error("Dataset not found at `data/reddit_dataset.csv`.")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — EVALUATION
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("🧪 Evaluation — Precision@8 across 5 Test Cases")

    st.markdown("""
**Metric: Precision@8**
> Out of 8 recommended subreddits, how many are truly relevant to the niche?

| Question | Answer |
|---|---|
| **Why this metric?** | Problem asks for exactly 8 results — quality of those 8 matters most |
| **What it measures** | Relevance of ranked recommendations |
| **Pass threshold** | ≥ 50% (4 of 8 subreddits relevant) |
| **Limitation** | Relevance judged by name keyword match — misses semantically relevant subs with non-obvious names (e.g. r/tasmaniatravel is hiking-relevant but name doesn't contain "hik") |
    """)

    import os
    run_eval = st.button("▶Run Evaluation Now (~2 min)", type="secondary")
    if run_eval:
        with st.spinner("Running 5 test cases with Sentence Transformers…"):
            from evaluator import run_evaluation
            run_evaluation()
        st.success("Evaluation complete! Results saved.")

    if os.path.exists("outputs/evaluation_results.json"):
        with open("outputs/evaluation_results.json") as f:
            eval_data = json.load(f)
        results = eval_data.get("results", [])
        avg     = eval_data.get("avg_precision_at_8", 0)

        ea,eb,ec = st.columns(3)
        ea.metric("Avg Precision@8",        f"{avg:.0%}")
        eb.metric("Tests Passed (≥ 50%)",   f"{sum(1 for r in results if r.get('precision_at_8',0) >= 0.5)}/5")
        ec.metric("Total Test Cases",       "5")

        apps       = [r["app_name"] for r in results]
        precisions = [r.get("precision_at_8",0) for r in results]
        fig = go.Figure(go.Bar(
            x=apps, y=precisions,
            marker_color=["#00c9a7" if p>=0.5 else "#fc5c65" for p in precisions],
            text=[f"{p:.0%}" for p in precisions], textposition="outside"
        ))
        fig.add_hline(y=0.5, line_dash="dash", line_color="#f7b731",
                      annotation_text="Pass threshold (50%)")
        fig.update_layout(title="Precision@8 per Test Case",
                          yaxis=dict(range=[0,1.15], tickformat=".0%"),
                          plot_bgcolor="#0f1117", paper_bgcolor="#0f1117",
                          font=dict(color="#c0c8e0"))
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Per-Test Details")
        for r in results:
            p      = r.get("precision_at_8",0)
            status = "PASS" if p >= 0.5 else "REVIEW"
            with st.expander(f"Test {r['test_id']}: {r['app_name']} — {p:.0%}  {status}"):
                st.markdown(f"**Returned:** {r.get('returned_subs',[])}")
                st.markdown(f"**Relevant hits:** {r.get('relevant_hits','?')} / 8")
                st.markdown(f"**Top relevance score:** {r.get('top_score',0):.4f}")
    else:
        st.info("Click **Run Evaluation Now** to generate results.")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — ARCHITECTURE
# ══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.subheader("System Architecture & Modeling Decisions")

    st.markdown("""
### End-to-End Pipeline
```
┌──────────────────────────────────────────────────────────────┐
│                        USER INPUT                            │
│   App name · Description · Niche · Audience · Keywords       │
└──────────────────────┬───────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────┐
│           kaggle_data.py  ── Data Layer                      │
│  • Load 5,057 Reddit posts from Kaggle CSV                   │
│  • Clean: fillna, dedup, min-length filter (≥20 chars)       │
│  • Build subreddit profiles: post_count, text, upvote_ratio, │
│    num_comments, avg_score, text_post_ratio                  │
│  • Keyword filter: name hits (3×weight) + text hits          │
└──────────────────────┬───────────────────────────────────────┘
                       │  161 profiles → ~16 keyword candidates
                       ▼
┌──────────────────────────────────────────────────────────────┐
│           ranker.py  ── ML Ranking Layer                     │
│  • Sentence Transformers: all-MiniLM-L6-v2 (384-dim)        │
│  • Cosine similarity: product_text vs subreddit profile text │
│  • Activity bonus: min(post_count/50000, 0.10)               │
│  • Builds: matched_keywords[], why[] explanations            │
└──────────────────────┬───────────────────────────────────────┘
                       │  Top 8 ranked subreddits
                       ▼
┌──────────────────────────────────────────────────────────────┐
│           output_plan.py  ── Output & Spam Layer             │
│  • scheduler.py → posting time + cadence                     │
│  • calculate_confidence() → 3-signal scoring                 │
│  • derive_rule_notes() → data-driven from real signals       │
│  • spam_check() → flags promotional language in posts        │
│  • post_generator.py → 3 unique posts per subreddit          │
└──────────────────────┬───────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────┐
│                     OUTPUT                                   │
│   posting_plan.json · Streamlit dashboard · Download         │
└──────────────────────────────────────────────────────────────┘
```

### Why Sentence Transformers?

| Model | Why Considered | Why Chosen / Rejected |
|---|---|---|
| **TF-IDF** | Simple, fast, no dependencies | ❌ Keyword matching only — "trail" ≠ "hiking" |
| **BM25** | Better keyword ranking than TF-IDF | ❌ Still lexical — misses semantic meaning |
| **OpenAI Embeddings** | Very high quality | ❌ Requires API key + cost — not viable for hackathon demo |
| **all-MiniLM-L6-v2** ✅ | Free, fast, offline, 384-dim | ✅ Semantic understanding + no API dependency |

**Key insight:** A user searching for "hiking dating app" should match r/outdoors even if that subreddit never uses the word "dating." Only semantic models can do this.

### Hybrid Retrieval Strategy 

```
Step 1 — Keyword filter (fast, O(n)):
  Score each subreddit: name_hits × 3 + text_hits
  → Returns ~16 candidates in milliseconds

Step 2 — Semantic ranking (slow, O(k)):
  Encode product text → 384-dim vector
  Encode each candidate → 384-dim vector
  Cosine similarity → relevance score 0–1
  → Runs only on 16 candidates, not all 161

Step 3 — Activity bonus:
  + min(post_count / 50000, 0.10)
  → Breaks ties toward more active communities
```

### Confidence Scoring (3 Signals)

```
Signal 1 — Semantic score:    ≥0.45→50pts | ≥0.30→35pts | ≥0.20→20pts
Signal 2 — Keyword matches:   2+→30pts | 1→20pts | 0→0pts
Signal 3 — Activity:          ≥200 posts→20pts | ≥80→15pts | ≥30→10pts

HIGH ≥ 65pts  |  MEDIUM ≥ 35pts  |  LOW < 35pts
```

### Limitations & Assumptions

| Limitation | Impact |
|---|---|
| Dataset is India/travel focused | Semantic scores land 0.20–0.45 (not 0.50–0.90) — thresholds calibrated accordingly |
| Only 5,057 posts across 1,421 subs | Most subs have < 30 posts — profiles are shallow |
| Posting time = global average | Not subreddit-specific; actual best times vary |
| Precision@8 judged by name matching | Misses semantically relevant subs with non-obvious names |
    """)

    st.markdown("### Spam Detection Logic ")
    st.code("""
# spam_check() — implemented in scheduler.py
SPAM_PHRASES = [
    "buy now", "sign up", "click here", "download now",
    "limited time", "free trial", "discount", "promo code",
    "check out my app", "install", "sign up at"
]

def spam_check(post_body: str) -> dict:
    body_lower = post_body.lower()
    flagged    = [p for p in SPAM_PHRASES if p in body_lower]
    return {
        "passes":  len(flagged) == 0,
        "flagged": flagged,
        "risk":    "high" if len(flagged) >= 2 else ("medium" if flagged else "low")
    }
    """, language="python")
