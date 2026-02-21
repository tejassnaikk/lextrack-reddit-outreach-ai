"""
evaluator.py
------------
5 test cases + Precision@8 metric + spam safety check + post uniqueness check.
Rubric Section 5: Evaluation, Grounding & Metrics (15 pts)

METRICS:
  Precision@8     — Out of 8 recommended subreddits, how many are truly relevant?
  Spam Safety     — What % of generated posts pass the spam_check()?
  Post Uniqueness — What % of post titles are unique across all 24 drafts?
  Completeness    — Did we return exactly 8 subreddits × 3 posts = 24 drafts?

WHY Precision@8?
  The problem asks for exactly 8 results. Precision@8 directly measures
  quality of those 8 choices. Pass threshold: ≥ 50% (4 of 8 relevant).

LIMITATION:
  Relevance is judged by subreddit name keyword match. A subreddit can be
  genuinely relevant even if its name doesn't contain the keyword
  (e.g. r/tasmaniatravel is relevant for hiking but name doesn't contain "hik").
"""

import json, os
from kaggle_data import load_reddit_dataset, build_subreddit_profiles, keyword_filter_subreddits
from ranker import build_product_text, rank_subreddits
from output_plan import build_output
from scheduler import spam_check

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
        "relevant_themes": ["mountain", "trek", "climb", "peak", "hik", "outdoor", "nature", "backpack", "garhwal"]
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
    print("=" * 60)

    df      = load_reddit_dataset("data/reddit_dataset.csv")
    results = []

    for test in TEST_CASES:
        print(f"\n📋 Test {test['test_id']}: {test['app_name']}")
        try:
            profiles   = build_subreddit_profiles(df, min_posts=5)
            candidates = keyword_filter_subreddits(profiles, test["keywords"])
            if not candidates:
                candidates = sorted(profiles.keys(),
                                    key=lambda s: profiles[s]["post_count"], reverse=True)[:100]

            product_text = build_product_text(
                test["description"], test["niche"], test["audience"], test["keywords"]
            )
            ranked = rank_subreddits(
                product_text, profiles, candidates, top_n=8,
                keywords=test["keywords"]   # ← fix: pass keywords so why[] is populated
            )
            output = build_output(test, ranked)

            # ── Check 1: Precision@8 ──────────────────────────────────────
            returned      = [r["name"] for r in ranked]
            relevant_hits = sum(1 for n in returned if is_relevant(n, test["relevant_themes"]))
            precision     = round(relevant_hits / 8, 3)

            # ── Check 2: Spam safety ──────────────────────────────────────
            all_posts   = output.get("post_drafts", [])
            spam_passes = sum(1 for p in all_posts if spam_check(p.get("body", ""))["passes"])
            spam_pct    = round(spam_passes / len(all_posts), 3) if all_posts else 0

            # ── Check 3: Post uniqueness ──────────────────────────────────
            titles        = [p.get("title", "") for p in all_posts]
            unique_titles = len(set(titles))
            unique_pct    = round(unique_titles / len(titles), 3) if titles else 0

            # ── Check 4: Completeness ─────────────────────────────────────
            completeness = len(ranked) == 8 and len(all_posts) == 24

            results.append({
                "test_id"          : test["test_id"],
                "app_name"         : test["app_name"],
                "returned_subs"    : returned,
                "relevant_hits"    : relevant_hits,
                "precision_at_8"   : precision,
                "spam_safety_pct"  : spam_pct,
                "unique_titles_pct": unique_pct,
                "completeness"     : completeness,
                "top_score"        : ranked[0]["score"] if ranked else 0,
                "status"           : "PASS" if precision >= 0.5 else "REVIEW"
            })

            print(f"   Precision@8:    {precision:.0%} ({relevant_hits}/8 relevant)  [{results[-1]['status']}]")
            print(f"   Spam safety:    {spam_pct:.0%} posts pass spam check")
            print(f"   Post uniqueness:{unique_pct:.0%} unique titles")
            print(f"   Completeness:   {'✅' if completeness else '❌'} (8 subs × 3 posts = 24)")

        except Exception as e:
            import traceback
            print(f"   ERROR: {e}")
            traceback.print_exc()
            results.append({
                "test_id": test["test_id"], "app_name": test["app_name"],
                "precision_at_8": 0, "status": "ERROR"
            })

    avg_precision = round(sum(r.get("precision_at_8",0) for r in results) / len(results), 3)
    avg_spam      = round(sum(r.get("spam_safety_pct",0) for r in results) / len(results), 3)
    avg_unique    = round(sum(r.get("unique_titles_pct",0) for r in results) / len(results), 3)
    passed        = sum(1 for r in results if r.get("status") == "PASS")

    print(f"\n{'='*60}")
    print(f"📊 Average Precision@8 : {avg_precision:.1%}")
    print(f"   Avg Spam Safety     : {avg_spam:.1%}")
    print(f"   Avg Post Uniqueness : {avg_unique:.1%}")
    print(f"   Tests Passed (≥50%) : {passed}/5")

    os.makedirs("outputs", exist_ok=True)
    out = {
        "results"             : results,
        "avg_precision_at_8"  : avg_precision,
        "avg_spam_safety_pct" : avg_spam,
        "avg_unique_titles_pct": avg_unique,
        "tests_passed"        : passed
    }
    with open("outputs/evaluation_results.json", "w") as f:
        json.dump(out, f, indent=2)
    print(f"   Saved: outputs/evaluation_results.json")
    return results, avg_precision


if __name__ == "__main__":
    run_evaluation()
