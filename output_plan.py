from post_generator import generate_posts
from scheduler import recommend_posting_time, recommend_cadence, calculate_confidence


def derive_rule_notes(sub):
    """
    Generate rule_notes dynamically from real data signals already in the sub dict.
    Each note is unique to the subreddit's profile — nothing is hardcoded.
    """
    notes = []
    sub_name        = sub.get("name", "this subreddit")
    text_ratio      = sub.get("text_post_ratio", 0.5)
    avg_comments    = sub.get("avg_comments", 0)
    avg_upvote_ratio = sub.get("avg_upvote_ratio", 0.5)
    top_post        = sub.get("top_post_title", "")

    # Text vs image/link preference
    if text_ratio >= 0.6:
        notes.append(
            f"Dataset: {int(text_ratio*100)}% text posts — r/{sub_name} "
            "strongly prefers written discussions over links/images"
        )
    elif text_ratio <= 0.15:
        notes.append(
            f"Dataset: only {int(text_ratio*100)}% text posts — r/{sub_name} "
            "is image/link driven; pair text with visuals"
        )
    else:
        notes.append(
            f"Dataset: {int(text_ratio*100)}% text post ratio — "
            f"r/{sub_name} accepts both text and link formats"
        )

    # Engagement level
    if avg_comments >= 10:
        notes.append(
            f"High engagement: avg {avg_comments:.0f} comments/post — "
            "discussion-style posts perform best"
        )
    elif avg_comments >= 3:
        notes.append(
            f"Moderate engagement: avg {avg_comments:.0f} comments/post — "
            "question posts tend to drive replies"
        )
    else:
        notes.append(
            f"Lower comment volume (avg {avg_comments:.0f}/post) — "
            "one strong post beats many weak ones"
        )

    # Community acceptance
    if avg_upvote_ratio >= 0.90:
        notes.append(
            f"Very accepting community (upvote ratio {avg_upvote_ratio:.0%}) — "
            "content is generally well received"
        )
    elif avg_upvote_ratio >= 0.75:
        notes.append(
            f"Moderately critical (upvote ratio {avg_upvote_ratio:.0%}) — "
            "ensure posts add genuine value"
        )
    else:
        notes.append(
            f"Critical community (upvote ratio {avg_upvote_ratio:.0%}) — "
            "avoid promotional language; lead with value"
        )

    # Top post example if available
    if top_post:
        notes.append(
            f"Top post example: \"{top_post[:80]}{'...' if len(top_post) > 80 else ''}\""
        )

    notes.append(
        f"Always verify current rules at reddit.com/r/{sub_name}/about/rules before posting"
    )
    return notes


def build_output(product, ranked_subs):
    """
    Builds the final JSON output.
    Confidence now uses 3 signals: score + keyword matches + post count.
    rule_notes are generated dynamically from real data signals — never hardcoded.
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

        # Generate rule_notes from real data signals (NOT from ranker dict)
        rule_notes = derive_rule_notes(sub)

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
