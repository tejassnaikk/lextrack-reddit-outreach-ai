import os
import json
import traceback

from kaggle_data import load_reddit_dataset, build_subreddit_profiles, keyword_filter_subreddits
from ranker import build_product_text, rank_subreddits
from output_plan import build_output

def run(product=None):
    print("✅ Starting LexTrack AI (Kaggle-only) pipeline...")

    # 1) Use passed-in product or fall back to default
    if product is None:
        product = {
            "name": "TrailMatch",
            "description": "A niche dating app for hikers to find romantic partners who love outdoor adventures.",
            "niche": "hiking",
            "audience": "Adults 20–35 who hike regularly and want a partner with the same lifestyle.",
            "keywords": ["hiking", "outdoors", "dating", "relationships"]
        }
    print(f"✅ Product: {product['name']}")

    # 2) Check dataset
    dataset_path = "data/reddit_dataset.csv"
    if not os.path.exists(dataset_path):
        raise FileNotFoundError(
            f"❌ Dataset not found at {dataset_path}. Put your Kaggle CSV there and name it reddit_dataset.csv"
        )
    print(f"✅ Dataset found: {dataset_path}")

    # 3) Load dataset
    print("⏳ Loading Kaggle Reddit dataset...")
    df = load_reddit_dataset(dataset_path)
    print(f"✅ Rows loaded: {len(df)}")
    print(f"✅ Columns: {list(df.columns)}")

    # 4) Build subreddit profiles
    print("⏳ Building subreddit profiles from Kaggle history...")
    profiles = build_subreddit_profiles(df, min_posts=5)
    print(f"✅ Subreddit profiles created: {len(profiles)}")
    if len(profiles) == 0:
        raise ValueError("No subreddit profiles created. Check that the dataset has at least 5 posts per subreddit.")

    # 5) Candidate shortlist
    print("⏳ Shortlisting candidates using keywords...")
    candidates = keyword_filter_subreddits(profiles, product["keywords"], max_subs=300)
    print(f"✅ Candidates found: {len(candidates)}")

    if len(candidates) == 0:
        print("⚠️ No keyword matches. Falling back to most active subreddits...")
        candidates = sorted(profiles.keys(), key=lambda s: profiles[s]["post_count"], reverse=True)[:300]
        print(f"✅ Fallback candidates: {len(candidates)}")

    # 6) Rank
    print("⏳ Ranking subreddits using semantic similarity (first run may download model)...")
    product_text = build_product_text(
        product["description"],
        product["niche"],
        product["audience"],
        product["keywords"]
    )
    ranked = rank_subreddits(product_text, profiles, candidates, top_n=8, keywords=product["keywords"])

    print("✅ Top subreddits:")
    for r in ranked:
        print(f"   #{r['rank']} r/{r['name']} score={r['score']} posts={r['post_count']}")

    # 7) Build output
    output = build_output(product, ranked)

    # 8) Save
    os.makedirs("outputs", exist_ok=True)
    out_path = "outputs/posting_plan.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"✅ Saved JSON plan to: {out_path}")
    print("🎉 Done!")
    return output

if __name__ == "__main__":
    try:
        run()
    except Exception as e:
        print("\n❌ Pipeline failed:")
        print(str(e))
        print("\n--- Traceback ---")
        print(traceback.format_exc())