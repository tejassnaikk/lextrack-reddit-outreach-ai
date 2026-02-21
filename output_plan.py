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

        # rule_notes derived entirely from dataset signals — nothing hardcoded
        upvote_ratio    = sub.get("avg_upvote_ratio", 0.9)
        avg_comments    = sub.get("avg_comments", 0)
        text_post_ratio = sub.get("text_post_ratio", 0.5)
        avg_score       = sub.get("avg_score", 0)

        rule_notes = []

        # Signal 1: upvote_ratio tells us how accepting the community is
        if upvote_ratio >= 0.95:
            rule_notes.append(f"Community has {upvote_ratio:.0%} avg upvote ratio — very accepting audience, posts rarely get downvoted")
        elif upvote_ratio >= 0.85:
            rule_notes.append(f"Community has {upvote_ratio:.0%} avg upvote ratio — moderately selective, keep posts genuine")
        else:
            rule_notes.append(f"Community has {upvote_ratio:.0%} avg upvote ratio — critical audience, avoid anything that feels promotional")

        # Signal 2: text_post_ratio tells us what post format works
        if text_post_ratio >= 0.6:
            rule_notes.append(f"Dataset shows {text_post_ratio:.0%} of top posts are text posts — community prefers written discussions over links")
        elif text_post_ratio <= 0.15:
            rule_notes.append(f"Dataset shows only {text_post_ratio:.0%} text posts — community is image/link driven, pair posts with a strong visual if possible")
        else:
            rule_notes.append(f"Dataset shows {text_post_ratio:.0%} text post ratio — community accepts both text and media posts")

        # Signal 3: avg_comments tells us engagement style
        if avg_comments >= 50:
            rule_notes.append(f"High discussion community — avg {avg_comments:.0f} comments per post, ask open-ended questions to drive replies")
        elif avg_comments >= 15:
            rule_notes.append(f"Moderate discussion — avg {avg_comments:.0f} comments per post, expect a few replies if post resonates")
        else:
            rule_notes.append(f"Low comment volume — avg {avg_comments:.0f} comments per post, community upvotes more than it comments")

        # Signal 4: avg_score tells us the bar to clear
        if avg_score >= 500:
            rule_notes.append(f"High scoring community — avg score {avg_score:.0f}, quality bar is high so make the post genuinely valuable")
        elif avg_score >= 100:
            rule_notes.append(f"Moderate scoring community — avg score {avg_score:.0f}, solid posts with real insight perform well")
        else:
            rule_notes.append(f"Avg score is {avg_score:.0f} — niche community, even modest posts can get good relative engagement")

        result["recommended_subreddits"].append({
            "rank"            : sub["rank"],
            "name"            : f"r/{sub['name']}",
            "score"           : sub["score"],
            "matched_keywords": matched_keywords,
            "why"             : sub["why"],
            "rule_notes"      : rule_notes,
            "best_post_time"  : best_time,
            "posting_cadence" : cadence,
            "confidence"      : confidence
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
