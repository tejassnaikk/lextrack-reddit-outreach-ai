from post_generator import generate_posts
from scheduler import recommend_posting_time, recommend_cadence

def build_output(product, ranked_subs):
    """
    Create the final JSON structure:
    - recommended_subreddits
    - post_drafts
    """
    result = {
        "product": product["name"],
        "product_description": product["description"],
        "recommended_subreddits": [],
        "post_drafts": []
    }

    for sub in ranked_subs:
        best_time, confidence = recommend_posting_time(sub["post_count"])
        cadence = recommend_cadence(sub["post_count"])

        result["recommended_subreddits"].append({
            "rank": sub["rank"],
            "name": f"r/{sub['name']}",
            "score": sub["score"],
            "why": sub["why"],
            "rule_notes": sub["rule_notes"],
            "best_post_time": best_time,
            "posting_cadence": cadence,
            "confidence": confidence
        })

        drafts = generate_posts(product["name"], product["niche"], product["audience"], sub["name"])  # pass subreddit name for unique posts
        for d in drafts:
            result["post_drafts"].append({
                "subreddit": f"r/{sub['name']}",
                **d
            })

    return result