SUBREDDIT_ANGLES = {
    "solotravel_india"  : ("solo travellers in India",       "planning mountain trips"),
    "rishikesh"         : ("Rishikesh visitors",              "adventure and wellness retreats"),
    "nationalpark"      : ("national park visitors",          "wildlife and trail experiences"),
    "nationalparks"     : ("national park enthusiasts",       "hiking trails and scenic views"),
    "earthporn"         : ("nature photographers",            "capturing landscapes and trails"),
    "solotravel"        : ("solo travellers worldwide",       "finding adventure companions"),
    "backpacking"       : ("backpackers",                     "long-distance trails and travel"),
    "campingandhiking"  : ("campers and hikers",              "overnight trail trips"),
    "outdoors"          : ("outdoor enthusiasts",             "day hikes and multi-day treks"),
    "hiking"            : ("dedicated hikers",                "trail reports and recommendations"),
    "desitravellers"    : ("Indian travellers",               "mountain destinations"),
    "india_tourism"     : ("tourists exploring India",        "hill stations and adventures"),
    "uttarakhand"       : ("Uttarakhand lovers",              "trekking routes and local culture"),
    "dehradun"          : ("Dehradun locals and visitors",    "nearby treks and getaways"),
    "travelinindia"     : ("travellers across India",         "offbeat routes and hidden gems"),
}
DEFAULT_ANGLE = ("outdoor adventure lovers", "hiking and nature experiences")


def generate_posts(app_name, niche, audience, subreddit_name="general"):
    """
    Generate 3 unique posts per subreddit.
    Titles always include subreddit_name to guarantee uniqueness across subreddits.
    """
    community, theme = SUBREDDIT_ANGLES.get(subreddit_name.lower(), DEFAULT_ANGLE)

    return [
        {
            "post_type": "question_post",
            # subreddit_name in title guarantees uniqueness across all 8 subreddits
            "title": f"r/{subreddit_name}: How do you meet others who are genuinely passionate about {niche}?",
            "body": (
                f"Been thinking about this a lot lately.\n\n"
                f"I've met great friends through {niche}, but romantic connections feel harder. "
                f"There's something different about finding someone who truly loves {theme} — "
                f"not just as a casual hobby.\n\n"
                f"For {community} here: have you ever connected romantically through this community "
                f"or similar spaces? What made it work (or not)?\n\n"
                f"Curious especially about what works for {audience.lower()}"
            )
        },
        {
            "post_type": "discussion_post",
            "title": f"r/{subreddit_name}: Does a shared passion for {niche} actually lead to better relationships?",
            "body": (
                f"Had an interesting conversation with a friend about this recently.\n\n"
                f"She matched with someone on a general app who claimed to love {niche}. "
                f"Turns out his version and hers were completely different levels. "
                f"That mismatch matters more than people think.\n\n"
                f"When two people from {community} connect, the baseline is already shared — "
                f"you skip that 'do they actually get this part of my life' phase.\n\n"
                f"But there's a downside too: smaller pool, awkward if things don't work out.\n\n"
                f"What's your experience — does {theme} bring people together romantically, or complicate things?"
            )
        },
        {
            "post_type": "resource_share",
            "title": f"r/{subreddit_name}: Things that actually helped me connect with people through {niche}",
            "body": (
                f"After a few years being part of {niche} communities, here's what I've noticed:\n\n"
                f"1) Recurring group activities beat one-off events — you need the 2nd and 3rd interaction\n"
                f"2) {theme.capitalize()} naturally filters for compatible lifestyle and energy\n"
                f"3) Don't force it — the best connections happen when you're focused on the activity first\n"
                f"4) Online communities like this one are underrated for finding people nearby\n\n"
                f"Would love to hear what's worked for {community} here.\n\n"
                f"(I'm also working on {app_name}, a niche app built around this idea — "
                f"but I'm here mainly to learn from real experiences.)"
            )
        },
    ]
