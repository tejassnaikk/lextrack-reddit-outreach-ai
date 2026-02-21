from post_generator import generate_posts
from scheduler import recommend_posting_time, recommend_cadence, calculate_confidence

def build_output(product, ranked_subs):
    """
    Builds the final JSON output.
    Confidence now uses 3 signals: score + keyword matches + post count.
    """
    result = {
        "product"               : product["name"],
        "product_description"   : product["description"],
        "recommended_subreddits": [],
        "post_drafts"           : []
    }

    keywords = product["keywords"]

    for sub in ranked_subs:
        best_time, _ = recommend_posting_time(sub["post_count"])
        cadence      = recommend_cadence(sub["post_count"])

        # matched_keywords comes directly from ranker.py — no recalculation needed
        matched_keywords = sub.get("matched_keywords", [])

        # Calculate confidence using all 3 signals
        confidence = calculate_confidence(
            score            = sub["score"],
            matched_keywords = matched_keywords,
            post_count       = sub["post_count"]
        )

        result["recommended_subreddits"].append({
            "rank"            : sub["rank"],
            "name"            : f"r/{sub['name']}",
            "score"           : sub["score"],
            "matched_keywords": matched_keywords,
            "why"             : sub["why"],
            "rule_notes"      : sub["rule_notes"],
            "best_post_time"  : best_time,
            "posting_cadence" : cadence,
            "confidence"      : confidence      # ← now uses 3 signals
        })

        # Generate unique posts per subreddit
        drafts = generate_posts(
            product["name"], product["niche"],
            product["audience"], sub["name"]
        )
        for d in drafts:
            result["post_drafts"].append({
                "subreddit": f"r/{sub['name']}",
                **d
            })

    return result
