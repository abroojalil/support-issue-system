"""Counting and averaging."""


def count_by(records, key):
    """Count how many records share each value of 'key'."""
    counts = {}
    for record in records:
        value = record[key]
        counts[value] = counts.get(value, 0) + 1
    return counts


def calculate_statistics(records):
    by_priority = {"High": 0, "Moderate": 0, "Low": 0}
    rating_total = 0
    for record in records:
        by_priority[record["priority"]] += 1
        rating_total += record["customer_rating"]
    total = len(records)
    average = round(rating_total / total, 2) if total else 0.0
    return {
        "total": total,
        "by_category": count_by(records, "category"),
        "by_priority": by_priority,
        "average_rating": average,
    }
