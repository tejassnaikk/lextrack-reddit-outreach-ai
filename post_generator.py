def generate_posts(app_name, niche, audience):
    """
    Generate safe, non-spammy drafts:
    - question post
    - discussion post
    - resource share
    """
    return [
        {
            "post_type": "question_post",
            "title": f"How do you meet people who are into {niche}?",
            "body": (
                f"I’m curious how people here meet others who share an interest in {niche}.\n\n"
                f"What’s worked best for you (events, communities, apps, friends-of-friends, etc.)?\n\n"
                f"I’m especially interested in what works for {audience}."
            )
        },
        {
            "post_type": "discussion_post",
            "title": f"Does niche-based dating work better than regular dating apps? ({niche})",
            "body": (
                f"I’ve noticed shared interests like {niche} can make conversations easier.\n"
                f"But niche communities can be small, and mixing hobbies + dating can be tricky.\n\n"
                f"What do you think—does niche dating help, or does it create new issues?"
            )
        },
        {
            "post_type": "resource_share",
            "title": f"A simple checklist for meeting people through {niche} communities",
            "body": (
                f"Here’s a quick checklist that helped me meet people through {niche}:\n\n"
                f"1) Prefer recurring meetups over one-time events\n"
                f"2) Start with shared activities first (low pressure)\n"
                f"3) Follow-up after events\n"
                f"4) Keep it respectful + clear\n\n"
                f"If it’s useful, I can share a cleaner template.\n"
                f"(Side note: I’m building {app_name}, but I’m here mainly to learn what actually works.)"
            )
        }
    ]