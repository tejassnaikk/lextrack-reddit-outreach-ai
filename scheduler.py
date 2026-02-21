def recommend_posting_time(post_count):
    """
    Returns best posting time based on post count activity.
    Timing is kept as a heuristic since dataset timestamps
    are not subreddit-specific enough for small communities.
    """
    if post_count >= 5000:
        return "Tue–Thu, 6–9 PM local time", "high"
    if post_count >= 1000:
        return "Wed–Fri, 6–8 PM local time", "medium"
    if post_count >= 100:
        return "Tue or Thu, 6–8 PM local time", "medium"
    return "Tuesday or Saturday, 6–8 PM local time", "medium"


def recommend_cadence(post_count):
    """
    Posting cadence based on community activity level.
    """
    if post_count >= 5000:
        return "2 posts/week max (space them out)"
    if post_count >= 1000:
        return "1–2 posts/week (test first)"
    return "1 post/week (start slow)"


def calculate_confidence(score, matched_keywords, post_count):
    """
    Calculates confidence using 3 real signals instead of just post_count.

    Signal 1 — Semantic similarity score (how relevant the subreddit is)
    Signal 2 — Keyword match strength (name match > text match)
    Signal 3 — Community activity (post count in dataset)

    Each signal contributes points to a total out of 100.
    Final confidence = high / medium / low based on total points.
    """

    points = 0

    # ── Signal 1: Semantic similarity score ──────────────
    # Score ranges from 0 to 1 — higher = more relevant
    if score >= 0.70:
        points += 50      # very strong semantic match
    elif score >= 0.50:
        points += 35      # strong match
    elif score >= 0.30:
        points += 20      # moderate match
    else:
        points += 5       # weak match

    # ── Signal 2: Keyword match strength ─────────────────
    # More matched keywords = stronger signal
    num_keywords = len(matched_keywords)
    if num_keywords >= 3:
        points += 30      # 3+ keywords matched
    elif num_keywords == 2:
        points += 20      # 2 keywords matched
    elif num_keywords == 1:
        points += 10      # 1 keyword matched
    else:
        points += 0       # no keyword match (pure semantic)

    # ── Signal 3: Community activity ─────────────────────
    # More posts = more data = more trustworthy
    if post_count >= 1000:
        points += 20
    elif post_count >= 100:
        points += 15
    elif post_count >= 50:
        points += 10
    elif post_count >= 10:
        points += 5
    else:
        points += 0

    # ── Final confidence level ────────────────────────────
    if points >= 70:
        return "high"
    elif points >= 40:
        return "medium"
    else:
        return "low"


def spam_check(title, body):
    """
    Checks a post title and body for spam signals.
    Used by evaluator.py to measure post quality.
    Returns (is_safe, list_of_flags).
    """
    flags = []
    spammy_words = [
        "download now", "check out", "sign up", "click here",
        "best app", "revolutionary", "free trial", "limited time",
        "don't miss", "act now", "buy now", "exclusive offer"
    ]

    title_lower = title.lower()
    body_lower  = body.lower()

    for word in spammy_words:
        if word in title_lower:
            flags.append(f"Spammy phrase in title: '{word}'")
        if word in body_lower:
            flags.append(f"Spammy phrase in body: '{word}'")

    if len(title) > 300:
        flags.append(f"Title too long: {len(title)} chars")
    if len(body) < 80:
        flags.append("Body too short — looks like spam")
    if body.count("http") > 2:
        flags.append(f"Too many links: {body.count('http')}")

    caps_ratio = sum(1 for c in title if c.isupper()) / max(len(title), 1)
    if caps_ratio > 0.35:
        flags.append("Too many capital letters in title")

    return len(flags) == 0, flags
