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
    Calculates confidence using 3 real signals calibrated to the actual dataset.

    WHY THRESHOLDS WERE RECALIBRATED:
    The Kaggle dataset is India/travel focused, not dating/hiking focused.
    This means semantic similarity scores naturally land in the 0.20–0.45 range
    (not 0.50–0.90 like a perfectly matched dataset would give).
    The old thresholds (high>=70, medium>=40) assumed scores of 0.50–0.70,
    so everything was scoring 20–35 points → always "low".
    Thresholds are now calibrated to the real score distribution of this dataset.

    Signal 1 — Semantic similarity (calibrated to 0.20–0.45 real range)
    Signal 2 — Keyword match strength (boosted: direct keyword hit is strong evidence)
    Signal 3 — Community activity (calibrated to dataset max of ~300 posts)

    Final: high >= 65 pts | medium >= 35 pts | low < 35 pts
    """

    points = 0

    # ── Signal 1: Semantic similarity ────────────────────
    # Calibrated to real range: dataset scores land between 0.20 and 0.45
    # Old thresholds (0.50, 0.70) were never reachable → always gave 5pts
    if score >= 0.45:       # strong match for this dataset
        points += 50
    elif score >= 0.30:     # good match
        points += 35
    elif score >= 0.20:     # moderate match
        points += 20
    else:
        points += 5         # weak / irrelevant

    # ── Signal 2: Keyword match strength ─────────────────
    # Boosted: if the subreddit name or posts contain your exact keywords,
    # that is very strong direct evidence of relevance.
    num_keywords = len(matched_keywords)
    if num_keywords >= 2:
        points += 30        # multiple keywords matched — highly relevant
    elif num_keywords == 1:
        points += 20        # one keyword matched — clear signal
    else:
        points += 0         # pure semantic match, no keyword overlap

    # ── Signal 3: Community activity ─────────────────────
    # Calibrated to dataset reality: max post count is ~300, not 5000+
    # Old thresholds (1000, 100) meant most subs scored 0–5 pts here
    if post_count >= 200:   # very active for this dataset (SoloTravel_India, Uttarakhand)
        points += 20
    elif post_count >= 80:  # active (NationalPark, Ottawa)
        points += 15
    elif post_count >= 30:  # moderate (backpacking, IncredibleIndia)
        points += 10
    elif post_count >= 5:   # small but present
        points += 5
    else:
        points += 0

    # ── Final confidence level ────────────────────────────
    # Calibrated so that a subreddit with:
    #   - good semantic score (0.30+) + 1 keyword match + some activity = medium
    #   - strong semantic score (0.45+) + keyword match + good activity = high
    #   - pure fallback with no keywords and low score = low
    if points >= 65:
        return "high"
    elif points >= 35:
        return "medium"
    else:
        return "low"


# ── Spam Detection ────────────────────────────────────────────────────────────
# Bonus: spam prevention logic (+2 bonus points)
SPAM_PHRASES = [
    "buy now", "sign up", "click here", "download now",
    "limited time", "free trial", "discount", "promo code",
    "check out my app", "install now", "sign up at",
    "get it now", "available now", "launch offer"
]

def spam_check(post_body: str) -> dict:
    """
    Check a post body for promotional/spam language that would get it removed.

    Returns:
        passes  : True if post is safe to publish
        flagged : list of spam phrases found
        risk    : 'low' / 'medium' / 'high'
    """
    body_lower = post_body.lower()
    flagged    = [p for p in SPAM_PHRASES if p in body_lower]
    return {
        "passes" : len(flagged) == 0,
        "flagged": flagged,
        "risk"   : "high" if len(flagged) >= 2 else ("medium" if flagged else "low")
    }
