from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Load embedding model once (first run may download model)
MODEL = SentenceTransformer("all-MiniLM-L6-v2")

def build_product_text(description, niche, audience, keywords):
    """
    Turn product details into one string so we can compare it to subreddit profiles.
    """
    keywords_text = " ".join(keywords)
    return f"{description}. Niche: {niche}. Audience: {audience}. Keywords: {keywords_text}"


def rank_subreddits(product_text, profiles, candidates, top_n=8):
    """
    Compare product_text vs each subreddit profile using semantic similarity.
    Add a small activity bonus so more active subs rank slightly higher.
    """
    product_vec = MODEL.encode([product_text])
    ranked = []

    # Fallback: if not enough candidates, expand to ALL profiles so we always return top_n
    search_pool = candidates if len(candidates) >= top_n else list(profiles.keys())

    for sub in search_pool:
        sub_text = profiles[sub]["text"]
        sub_vec = MODEL.encode([sub_text])

        similarity = float(cosine_similarity(product_vec, sub_vec)[0][0])
        activity_bonus = min(profiles[sub]["post_count"] / 50000, 0.10)

        score = min(similarity + activity_bonus, 1.0)

        ranked.append({
            "name": sub,
            "score": round(score, 4),
            "post_count": profiles[sub]["post_count"],
            "why": [
                "High semantic similarity between product and subreddit discussions (Kaggle dataset)",
                f"Activity signal from dataset: {profiles[sub]['post_count']} posts/comments"
            ],
            "rule_notes": [
                "Kaggle dataset does not contain subreddit rules—check rules before real posting",
                "Avoid spam: prefer question/discussion/resource posts first"
            ]
        })

    ranked.sort(key=lambda x: x["score"], reverse=True)

    top = ranked[:top_n]
    for i, r in enumerate(top, start=1):
        r["rank"] = i

    return top