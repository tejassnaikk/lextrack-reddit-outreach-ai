def recommend_posting_time(post_count):
    """
    Simple heuristic because Kaggle data might not include timestamps reliably.
    """
    if post_count >= 5000:
        return "Tue–Thu, 6–9 PM local time", "high"
    if post_count >= 1000:
        return "Wed–Fri, 6–8 PM local time", "medium"
    return "Weekday evenings", "low"


def recommend_cadence(post_count):
    """
    Another simple heuristic based on activity level.
    """
    if post_count >= 5000:
        return "2 posts/week max (space them out)"
    if post_count >= 1000:
        return "1–2 posts/week (test first)"
    return "1 post/week (start slow)"