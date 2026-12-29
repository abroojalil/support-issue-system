"""Python rules that decide the category and priority of each complaint."""

CATEGORY_KEYWORDS = {
    "Payment": ["payment", "pay", "paid", "charge", "charged", "refund", "invoice", "card",
                "discount", "price", "bill", "money", "checkout"],
    "Delivery": ["delivery", "delivered", "parcel", "package", "courier", "tracking", "late",
                 "arrive", "arrived", "shipping", "box"],
    "Product Defect": ["broke", "broken", "defect", "faulty", "damaged", "scratch", "melted",
                       "smoking", "burning", "stopped working"],
    "Customer Service": ["agent", "agents", "support", "rude", "reply", "replies", "service",
                         "waited"],
    "Account": ["account", "password", "log in", "login", "profile", "hacked", "emails"],
}

URGENT_WORDS = ["unauthorised", "unauthorized", "hacked", "charged twice", "smoking",
                "burning", "burn", "fire",
                "nearly cut", "cut my hand", "cut myself", "melted", "shock", "consumer protection"]


def normalise_for_search(text):
    """Lower case, punctuation replaced by spaces, so we can match whole words."""
    letters = []
    for char in text.lower():
        letters.append(char if char.isalnum() else " ")
    return " " + " ".join("".join(letters).split()) + " "


def find_words(text, words):
    """Return the words or phrases from the list that appear in the text."""
    searchable = normalise_for_search(text)
    found = []
    for word in words:
        if f" {word} " in searchable:
            found.append(word)
    return found


def score_categories(text):
    """Return {category: list of matched keywords} for categories with any match."""
    matches = {}
    for category, words in CATEGORY_KEYWORDS.items():
        found = find_words(text, words)
        if found:
            matches[category] = found
    return matches


def classify_category(text, entered_category):
    """Most keyword matches wins. The form category breaks ties and fills gaps."""
    matches = score_categories(text)
    if not matches:
        return entered_category
    best = 0
    for found in matches.values():
        best = max(best, len(found))
    leaders = []
    for category, found in matches.items():
        if len(found) == best:
            leaders.append(category)
    if entered_category in leaders:
        return entered_category
    return leaders[0]


def classify_priority(text, priority_score, rating):
    """Return (priority, reason). Urgent words come first, then the numbers."""
    urgent = find_words(text, URGENT_WORDS)
    if urgent:
        return "High", "urgent words: " + ", ".join(urgent)
    if priority_score >= 8:
        return "High", f"priority score {priority_score} is 8 or more"
    if priority_score >= 5:
        return "Moderate", f"priority score {priority_score} is between 5 and 7"
    if rating <= 2:
        return "Moderate", f"low customer rating of {rating}"
    return "Low", "no urgent words, low score and fair rating"


def classify_all(records):
    """Add category, priority and the reasons to every record."""
    for record in records:
        text = record["clean_text"]
        record["category"] = classify_category(text, record["entered_category"])
        record["matched_words"] = score_categories(text)
        priority, reason = classify_priority(text, record["priority_score"],
                                             record["customer_rating"])
        record["priority"] = priority
        record["priority_reason"] = reason
    return records
