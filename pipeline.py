# pipeline.py
import os
import json
import traceback

from kaggle_data import load_reddit_dataset, build_subreddit_profiles, keyword_filter_subreddits
from ranker import build_product_text, rank_subreddits
from output_plan import build_output

def run_product(product, dataset_path="data/reddit_dataset.csv", top_n=8):
    """
    Run the Kaggle-only pipeline for ANY product dict.
    Returns the final JSON output (Python dict).
    """
    print("✅ Starting pipeline for:", product["name"])

    if not os.path.exists(dataset_path):
        raise FileNotFoundError(f"Dataset not found at {dataset_path}")

    df = load_reddit_dataset(dataset_path)
    profiles = build_subreddit_profiles(df, min_posts=5)  # lowered from 30 → more subreddits qualify

    candidates = keyword_filter_subreddits(profiles, product["keywords"], max_subs=300)
    if len(candidates) == 0:
        # fallback: most active
        candidates = sorted(profiles.keys(), key=lambda s: profiles[s]["post_count"], reverse=True)[:300]

    product_text = build_product_text(
        product["description"], product["niche"], product["audience"], product["keywords"]
    )
    ranked = rank_subreddits(product_text, profiles, candidates, top_n=top_n, keywords=product["keywords"])  # pass keywords so why field shows matched terms

    output = build_output(product, ranked)

    os.makedirs("outputs", exist_ok=True)
    out_path = "outputs/posting_plan.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    return output

def run():
    """Keeps terminal usage working (optional wrapper)."""
    product = {
        "name": "TrailMatch",
        "description": "A niche dating app for hikers to find romantic partners who love outdoor adventures.",
        "niche": "hiking",
        "audience": "Adults 20–35 who hike regularly and want a partner with the same lifestyle.",
        "keywords": ["hiking", "outdoors", "dating", "relationships"]
    }
    return run_product(product)

if __name__ == "__main__":
    try:
        _ = run()
        print("✅ Done!")
    except Exception as e:
        print("\n❌ Pipeline failed:")
        print(str(e))
        print("\n--- Traceback ---")
        print(traceback.format_exc())