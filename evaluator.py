"""
evaluator.py
------------
5 test cases + Precision@8 metric.
Rubric Section 5: Evaluation, Grounding & Metrics (15 pts)

METRIC: Precision@8
  What it measures : Out of 8 recommended subreddits, how many are truly relevant?
  Why chosen       : Problem asks for exactly 8 results — quality of those 8 matters
  Limitation       : Relevance has a subjective element; a subreddit may be relevant
                     even if not in our expected keyword list
"""

import json, os
from kaggle_data import load_reddit_dataset, build_subreddit_profiles, keyword_filter_subreddits
from ranker import build_product_text, rank_subreddits
from output_plan import build_output

# 5 test cases — each has a different niche dating app
TEST_CASES = [
    {
        "test_id"        : 1,
        "app_name"       : "TrailMatch",
        "description"    : "A niche dating app for hikers to find romantic partners who love outdoor adventures.",
        "niche"          : "hiking",
        "audience"       : "Adults 20-35 who hike regularly and want a partner with the same lifestyle.",
        "keywords"       : ["hiking", "outdoors", "dating", "relationships"],
        "relevant_themes": ["hik", "outdoor", "trail", "nature", "travel", "national", "camp", "adventure"]
    },
    {
        "test_id"        : 2,
        "app_name"       : "TravelDate",
        "description"    : "A dating app for solo travellers to find companions and romance on the road.",
        "niche"          : "travel",
        "audience"       : "Solo travellers aged 25-40 who explore destinations alone.",
        "keywords"       : ["travel", "solo", "backpacking", "adventure"],
        "relevant_themes": ["travel", "solo", "backpack", "adventure", "trip", "tourism", "wander"]
    },
    {
        "test_id"        : 3,
        "app_name"       : "PeakLove",
        "description"    : "Dating app for mountain trekkers seeking like-minded romantic partners.",
        "niche"          : "trekking",
        "audience"       : "Mountain enthusiasts aged 22-40 who trek regularly.",
        "keywords"       : ["trekking", "mountain", "climbing", "peaks", "outdoors"],
        "relevant_themes": ["mountain", "trek", "climb", "peak", "hik", "outdoor", "nature"]
    },
    {
        "test_id"        : 4,
        "app_name"       : "NatureMate",
        "description"    : "Dating app for nature lovers and wildlife enthusiasts.",
        "niche"          : "nature",
        "audience"       : "Nature lovers aged 20-38 who visit national parks and wildlife sanctuaries.",
        "keywords"       : ["nature", "wildlife", "national park", "outdoors"],
        "relevant_themes": ["nature", "wildlife", "national", "park", "forest", "earth", "scenic"]
    },
    {
        "test_id"        : 5,
        "app_name"       : "AdventureLink",
        "description"    : "Dating app for adrenaline seekers who want adventure partners and romance.",
        "niche"          : "adventure",
        "audience"       : "Adventure sports lovers aged 22-35.",
        "keywords"       : ["adventure", "outdoors", "sports", "extreme", "travel"],
        "relevant_themes": ["adventure", "outdoor", "sport", "trek", "travel", "nature", "trail"]
    }
]


def is_relevant(subreddit_name, relevant_themes):
    """A subreddit counts as relevant if its name contains any expected theme."""
    sub_lower = subreddit_name.lower()
    return any(theme in sub_lower for theme in relevant_themes)


def run_evaluation():
    print("\n🧪 Running Evaluation — 5 Test Cases")
    print("=" * 55)

    df       = load_reddit_dataset("data/reddit_dataset.csv")
    results  = []

    for test in TEST_CASES:
        print(f"\n📋 Test {test['test_id']}: {test['app_name']}")
        try:
            profiles   = build_subreddit_profiles(df, min_posts=5)
            candidates = keyword_filter_subreddits(profiles, test["keywords"])
            if not candidates:
                candidates = sorted(profiles.keys(), key=lambda s: profiles[s]["post_count"], reverse=True)[:100]

            product_text = build_product_text(test["description"], test["niche"], test["audience"], test["keywords"])
            ranked       = rank_subreddits(product_text, profiles, candidates, top_n=8)

            returned      = [r["name"] for r in ranked]
            relevant_hits = sum(1 for n in returned if is_relevant(n, test["relevant_themes"]))
            precision     = round(relevant_hits / 8, 3)

            results.append({
                "test_id"       : test["test_id"],
                "app_name"      : test["app_name"],
                "returned_subs" : returned,
                "relevant_hits" : relevant_hits,
                "precision_at_8": precision,
                "top_score"     : ranked[0]["score"] if ranked else 0,
                "status"        : "PASS" if precision >= 0.5 else "REVIEW"
            })
            print(f"   Returned : {returned}")
            print(f"   Precision@8: {precision:.0%} ({relevant_hits}/8 relevant) [{results[-1]['status']}]")

        except Exception as e:
            print(f"   ERROR: {e}")
            results.append({"test_id": test["test_id"], "app_name": test["app_name"], "precision_at_8": 0, "status": "ERROR"})

    avg    = round(sum(r["precision_at_8"] for r in results) / len(results), 3)
    passed = sum(1 for r in results if r.get("status") == "PASS")

    print(f"\n{'='*55}")
    print(f"📊 Average Precision@8 : {avg:.1%}")
    print(f"   Tests Passed (≥50%) : {passed}/5")

    os.makedirs("outputs", exist_ok=True)
    with open("outputs/evaluation_results.json", "w") as f:
        json.dump({"results": results, "avg_precision_at_8": avg}, f, indent=2)
    print(f"   Results saved: outputs/evaluation_results.json")
    return results, avg


if __name__ == "__main__":
    run_evaluation()
