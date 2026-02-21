import pandas as pd

# Common possible text columns in Reddit datasets
TEXT_COLS = ["title", "body", "selftext", "text", "comment", "comments", "content"]

def load_reddit_dataset(path="data/reddit_dataset.csv"):
    """
    Load Kaggle Reddit dataset and standardize to:
    - subreddit (lowercase)
    - text (combined)
    """
    df = pd.read_csv(path)

    # Find subreddit column
    subreddit_candidates = [c for c in df.columns if c.lower() in ["subreddit", "subreddit_name", "sub"]]
    if not subreddit_candidates:
        raise ValueError(f"Could not find a subreddit column. Columns found: {list(df.columns)}")
    sub_col = subreddit_candidates[0]

    # Find available text columns
    available_text_cols = [c for c in df.columns if c.lower() in TEXT_COLS]
    if not available_text_cols:
        raise ValueError(
            f"Could not find any text columns among {TEXT_COLS}. Columns found: {list(df.columns)}"
        )

    df["subreddit"] = df[sub_col].astype(str).str.lower().str.strip()

    # Combine all available text columns into one text field
    df["text"] = df[available_text_cols].fillna("").astype(str).agg(" ".join, axis=1)
    df["text"] = df["text"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()

    # Basic cleanup
    df = df.dropna(subset=["subreddit", "text"])
    df = df[df["text"].str.len() >= 20]

    return df


def build_subreddit_profiles(df, min_posts=5, max_posts_per_sub=200):  # lowered from 30 → more subreddits qualify
    """
    Build a profile for each subreddit based on historical text in Kaggle dataset.
    Profile includes:
    - post_count (activity signal)
    - text (combined sample of posts/comments)
    """
    profiles = {}
    grouped = df.groupby("subreddit")

    for sub, group in grouped:
        if len(group) < min_posts:
            continue

        sample = group.head(max_posts_per_sub)
        combined_text = " ".join(sample["text"].tolist())

        profiles[sub] = {
            "post_count"      : int(len(group)),
            "text"            : combined_text[:8000],
            "avg_upvote_ratio": round(float(group["upvote_ratio"].mean()), 2) if "upvote_ratio" in group.columns else 0.9,
            "avg_comments"    : round(float(group["num_comments"].mean()), 1)  if "num_comments" in group.columns else 0,
            "avg_score"       : round(float(group["score"].mean()), 1)         if "score" in group.columns else 0,
            "text_post_ratio" : round(float(group["is_self"].mean()), 2)       if "is_self" in group.columns else 0.5,
        }

    return profiles


def keyword_filter_subreddits(profiles, keywords, max_subs=300):
    """
    Fast shortlist using keyword hits before running embeddings.
    Returns up to max_subs subreddit names.
    """
    keywords = [k.lower().strip() for k in keywords if k.strip()]
    scored = []

    for sub, info in profiles.items():
        t = info["text"].lower()
        text_hits = sum(1 for k in keywords if k in t)
        # Also check subreddit NAME — never miss r/hiking, r/outdoors etc.
        name_hits = sum(1 for k in keywords if k in sub.lower()) * 3
        hits = text_hits + name_hits
        if hits > 0:
            scored.append((sub, hits, info["post_count"]))

    # Sort by keyword hits then activity
    scored.sort(key=lambda x: (x[1], x[2]), reverse=True)
    return [x[0] for x in scored[:max_subs]]