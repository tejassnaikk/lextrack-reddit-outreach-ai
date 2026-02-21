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


def rank_subreddits(product_text, profiles, candidates, top_n=8, keywords=None):
    """
    Compare product_text vs each subreddit profile using semantic similarity.
    Add a small activity bonus so more active subs rank slightly higher.
    keywords param added so matched keywords appear in the why field.
    """
    product_vec = MODEL.encode([product_text])
    ranked = []
    keywords_lower = [k.lower().strip() for k in (keywords or [])]

    # Fallback: only expand to all profiles if NO candidates at all were found
    search_pool = candidates if candidates else list(profiles.keys())

    # Batch encode all subreddit texts at once — much faster than one-by-one
    sub_texts = [profiles[sub]["text"] for sub in search_pool]
    sub_vecs  = MODEL.encode(sub_texts, batch_size=32, show_progress_bar=False)

    for i, sub in enumerate(search_pool):
        sub_text   = profiles[sub]["text"]
        sub_vec    = sub_vecs[i].reshape(1, -1)

        similarity = float(cosine_similarity(product_vec, sub_vec)[0][0])
        activity_bonus = min(profiles[sub]["post_count"] / 50000, 0.10)

        score = min(similarity + activity_bonus, 1.0)

        # Find which keywords actually matched in this subreddit text or name
        sub_text_lower = sub_text.lower()
        sub_name_lower = sub.lower()
        matched_in_text = [k for k in keywords_lower if k in sub_text_lower]
        matched_in_name = [k for k in keywords_lower if k in sub_name_lower]
        all_matched = list(set(matched_in_name + matched_in_text))

        # Build specific why reasons
        why = []
        if all_matched:
            why.append(f"Keyword matches found: {', '.join(all_matched)}")
        if matched_in_name:
            why.append(f"Subreddit name directly contains: {', '.join(matched_in_name)}")
        why.append(f"Semantic similarity score: {round(similarity, 4)} (meaning-based match via Sentence Transformers)")
        why.append(f"Community activity: {profiles[sub]['post_count']} posts in dataset")

        ranked.append({
            "name"            : sub,
            "score"           : round(score, 4),
            "post_count"      : profiles[sub]["post_count"],
            "matched_keywords": all_matched,
            "why"             : why,
            # Pass dataset signals through so output_plan can derive rule_notes from real data
            "avg_upvote_ratio": profiles[sub].get("avg_upvote_ratio", 0.9),
            "avg_comments"    : profiles[sub].get("avg_comments", 0),
            "avg_score"       : profiles[sub].get("avg_score", 0),
            "text_post_ratio" : profiles[sub].get("text_post_ratio", 0.5),
        })

    ranked.sort(key=lambda x: x["score"], reverse=True)

    top = ranked[:top_n]
    for i, r in enumerate(top, start=1):
        r["rank"] = i

    return top