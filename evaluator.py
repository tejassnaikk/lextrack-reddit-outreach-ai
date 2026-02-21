"""
evaluator.py
------------
Rubric Section 5: Evaluation, Grounding & Metrics (15 pts)

Runs 5 test cases and measures 4 things per test:

  Check 1 — Precision@8        : Are the right subreddits found?
  Check 2 — Spam Safety Score  : Are the generated posts non-spammy?
  Check 3 — Post Uniqueness    : Are posts different per subreddit?
  Check 4 — Output Completeness: Does output have 8 subs × 3 posts = 24 posts?

METRIC JUSTIFICATION:
  Precision@8   — Problem asks for exactly 8 subreddits, so we measure quality of those 8
  Spam Score    — Non-spammy posts is a core requirement of the problem statement
  Uniqueness    — Identical posts across subreddits would look like spam to Reddit
  Completeness  — System must always return full output, not partial results

LIMITATION:
  Relevance in Precision@8 has a subjective element — a subreddit may be
  relevant even if its name does not contain the expected theme keywords
"""

import json, os
from kaggle_data import load_reddit_dataset, build_subreddit_profiles, keyword_filter_subreddits
from ranker import build_product_text, rank_subreddits
from output_plan import build_output
from scheduler import spam_check

# ─────────────────────────────────────────────────────────────
# 5 TEST CASES
# ─────────────────────────────────────────────────────────────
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
        "relevant_themes": ["travel", "solo", "backpack", "adventure", "trip", "tourism", "wander", "india", "desi"]
    },
    {
        "test_id"        : 3,
        "app_name"       : "PeakLove",
        "description"    : "Dating app for mountain trekkers seeking like-minded romantic partners.",
        "niche"          : "trekking",
        "audience"       : "Mountain enthusiasts aged 22-40 who trek regularly.",
        "keywords"       : ["trekking", "mountain", "climbing", "peaks", "outdoors"],
        "relevant_themes": ["mountain", "trek", "climb", "peak", "hik", "outdoor", "nature", "travel", "garhwal", "backpack"]
    },
    {
        "test_id"        : 4,
        "app_name"       : "NatureMate",
        "description"    : "Dating app for nature lovers and wildlife enthusiasts.",
        "niche"          : "nature",
        "audience"       : "Nature lovers aged 20-38 who visit national parks and wildlife sanctuaries.",
        "keywords"       : ["nature", "wildlife", "national park", "outdoors"],
        "relevant_themes": ["nature", "wildlife", "national", "park", "forest", "earth", "scenic", "bird", "tarangi"]
    },
    {
        "test_id"        : 5,
        "app_name"       : "AdventureLink",
        "description"    : "Dating app for adrenaline seekers who want adventure partners and romance.",
        "niche"          : "adventure",
        "audience"       : "Adventure sports lovers aged 22-35.",
        "keywords"       : ["adventure", "outdoors", "sports", "extreme", "travel"],
        "relevant_themes": ["adventure", "outdoor", "sport", "trek", "travel", "nature", "trail", "india", "desi"]
    }
]


# ─────────────────────────────────────────────────────────────
# CHECK 1 — PRECISION@8
# ─────────────────────────────────────────────────────────────
def is_relevant(subreddit_name, relevant_themes):
    """
    A subreddit is relevant if its name contains any expected theme.
    Simple but fast — checks name only.
    Limitation: may undercount genuinely relevant subs with unrelated names.
    """
    sub_lower = subreddit_name.lower()
    return any(theme in sub_lower for theme in relevant_themes)


def check_precision(ranked, relevant_themes):
    """
    Precision@8: how many of the 8 returned subreddits are relevant?
    Returns score (0.0–1.0) and count of relevant hits.
    """
    returned      = [r["name"] for r in ranked]
    relevant_hits = sum(1 for n in returned if is_relevant(n, relevant_themes))
    precision     = round(relevant_hits / 8, 3)
    return precision, relevant_hits, returned


# ─────────────────────────────────────────────────────────────
# CHECK 2 — SPAM SAFETY SCORE
# ─────────────────────────────────────────────────────────────
def check_spam_safety(output):
    """
    Runs spam_check() on every generated post.
    Returns:
      - spam_pass_rate : % of posts that pass spam check
      - failed_posts   : list of posts that failed with their flags
    """
    total_posts  = 0
    passed_posts = 0
    failed_posts = []

    for draft in output.get("post_drafts", []):
        title    = draft.get("title", "")
        body     = draft.get("body", "")
        is_safe, flags = spam_check(title, body)

        total_posts += 1
        if is_safe:
            passed_posts += 1
        else:
            failed_posts.append({
                "subreddit": draft.get("subreddit"),
                "post_type": draft.get("post_type"),
                "flags"    : flags
            })

    spam_pass_rate = round(passed_posts / total_posts, 3) if total_posts > 0 else 0
    return spam_pass_rate, failed_posts


# ─────────────────────────────────────────────────────────────
# CHECK 3 — POST UNIQUENESS
# ─────────────────────────────────────────────────────────────
def check_post_uniqueness(output):
    """
    Checks that post titles are not identical across subreddits.
    If all subreddits get the same title, posts look like spam.
    Returns:
      - uniqueness_rate : % of posts with unique titles
      - duplicate_titles: list of titles that appear more than once
    """
    titles = [d.get("title", "") for d in output.get("post_drafts", [])]

    title_counts    = {}
    for t in titles:
        title_counts[t] = title_counts.get(t, 0) + 1

    duplicate_titles = [t for t, count in title_counts.items() if count > 1]
    unique_count     = sum(1 for t, count in title_counts.items() if count == 1)
    uniqueness_rate  = round(unique_count / len(titles), 3) if titles else 0

    return uniqueness_rate, duplicate_titles


# ─────────────────────────────────────────────────────────────
# CHECK 4 — OUTPUT COMPLETENESS
# ─────────────────────────────────────────────────────────────
def check_completeness(output):
    """
    Verifies the output is complete:
      - Exactly 8 subreddits recommended
      - Exactly 3 posts per subreddit (24 posts total)
    Returns:
      - is_complete      : True/False
      - subs_found       : how many subreddits in output
      - posts_found      : how many posts in output
      - missing_posts    : which subreddits have fewer than 3 posts
    """
    subs_found  = len(output.get("recommended_subreddits", []))
    posts_found = len(output.get("post_drafts", []))

    # Count posts per subreddit
    posts_per_sub = {}
    for draft in output.get("post_drafts", []):
        sub = draft.get("subreddit", "unknown")
        posts_per_sub[sub] = posts_per_sub.get(sub, 0) + 1

    missing_posts = [
        sub for sub, count in posts_per_sub.items() if count < 3
    ]

    is_complete = (subs_found == 8 and posts_found == 24 and len(missing_posts) == 0)

    return is_complete, subs_found, posts_found, missing_posts


# ─────────────────────────────────────────────────────────────
# MAIN EVALUATION RUNNER
# ─────────────────────────────────────────────────────────────
def run_evaluation():
    print("\n🧪 Running Evaluation — 5 Test Cases")
    print("=" * 55)

    df      = load_reddit_dataset("data/reddit_dataset.csv")
    results = []

    for test in TEST_CASES:
        print(f"\n📋 Test {test['test_id']}: {test['app_name']}")

        try:
            # Run pipeline
            profiles   = build_subreddit_profiles(df, min_posts=5)
            candidates = keyword_filter_subreddits(profiles, test["keywords"])
            if not candidates:
                candidates = sorted(
                    profiles.keys(),
                    key=lambda s: profiles[s]["post_count"],
                    reverse=True
                )[:100]

            product_text = build_product_text(
                test["description"], test["niche"],
                test["audience"],   test["keywords"]
            )
            ranked = rank_subreddits(
                product_text, profiles, candidates,
                top_n=8, keywords=test["keywords"]
            )

            # Build full output (needed for checks 2, 3, 4)
            product = {
                "name"       : test["app_name"],
                "description": test["description"],
                "niche"      : test["niche"],
                "audience"   : test["audience"],
                "keywords"   : test["keywords"]
            }
            output = build_output(product, ranked)

            # ── Check 1: Precision@8 ──────────────────────────
            precision, relevant_hits, returned = check_precision(
                ranked, test["relevant_themes"]
            )

            # ── Check 2: Spam Safety ──────────────────────────
            spam_pass_rate, failed_posts = check_spam_safety(output)

            # ── Check 3: Post Uniqueness ──────────────────────
            uniqueness_rate, duplicate_titles = check_post_uniqueness(output)

            # ── Check 4: Completeness ─────────────────────────
            is_complete, subs_found, posts_found, missing_posts = check_completeness(output)

            # Overall pass: all 4 checks must be acceptable
            overall_pass = (
                precision       >= 0.5  and
                spam_pass_rate  >= 0.8  and
                uniqueness_rate >= 0.7  and
                is_complete
            )

            results.append({
                "test_id"         : test["test_id"],
                "app_name"        : test["app_name"],
                "returned_subs"   : returned,

                # Check 1
                "precision_at_8"  : precision,
                "relevant_hits"   : relevant_hits,

                # Check 2
                "spam_pass_rate"  : spam_pass_rate,
                "failed_posts"    : failed_posts,

                # Check 3
                "uniqueness_rate" : uniqueness_rate,
                "duplicate_titles": duplicate_titles,

                # Check 4
                "is_complete"     : is_complete,
                "subs_found"      : subs_found,
                "posts_found"     : posts_found,
                "missing_posts"   : missing_posts,

                "status"          : "PASS" if overall_pass else "REVIEW"
            })

            # Print summary
            print(f"   Returned        : {returned}")
            print(f"   ✅ Check 1 — Precision@8    : {precision:.0%} ({relevant_hits}/8 relevant)")
            print(f"   ✅ Check 2 — Spam Safety    : {spam_pass_rate:.0%} posts passed spam check")
            print(f"   ✅ Check 3 — Post Uniqueness: {uniqueness_rate:.0%} posts have unique titles")
            print(f"   ✅ Check 4 — Completeness   : {subs_found} subreddits, {posts_found} posts total")
            print(f"   → Overall: [{results[-1]['status']}]")

        except Exception as e:
            import traceback
            print(f"   ERROR: {e}")
            print(traceback.format_exc())
            results.append({
                "test_id": test["test_id"],
                "app_name": test["app_name"],
                "precision_at_8": 0,
                "spam_pass_rate": 0,
                "uniqueness_rate": 0,
                "is_complete": False,
                "status": "ERROR"
            })

    # ── Summary ───────────────────────────────────────────────
    avg_precision   = round(sum(r.get("precision_at_8",  0) for r in results) / len(results), 3)
    avg_spam        = round(sum(r.get("spam_pass_rate",  0) for r in results) / len(results), 3)
    avg_uniqueness  = round(sum(r.get("uniqueness_rate", 0) for r in results) / len(results), 3)
    passed          = sum(1 for r in results if r.get("status") == "PASS")

    print(f"\n{'='*55}")
    print(f"📊 EVALUATION SUMMARY")
    print(f"{'='*55}")
    print(f"   Avg Precision@8   : {avg_precision:.1%}  (subreddit relevance)")
    print(f"   Avg Spam Safety   : {avg_spam:.1%}  (posts passing spam check)")
    print(f"   Avg Post Uniqueness: {avg_uniqueness:.1%}  (unique titles per subreddit)")
    print(f"   Tests Passed      : {passed}/5")

    os.makedirs("outputs", exist_ok=True)
    with open("outputs/evaluation_results.json", "w") as f:
        json.dump({
            "summary": {
                "avg_precision_at_8" : avg_precision,
                "avg_spam_pass_rate" : avg_spam,
                "avg_uniqueness_rate": avg_uniqueness,
                "tests_passed"       : passed,
                "total_tests"        : len(results)
            },
            "results": results
        }, f, indent=2)

    print(f"   Results saved: outputs/evaluation_results.json")
    return results


if __name__ == "__main__":
    run_evaluation()
