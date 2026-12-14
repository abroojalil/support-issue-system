"""Compare Python and AI classifications and find the most critical issues."""

PRIORITY_WEIGHT = {"High": 3, "Moderate": 2, "Low": 1}


def safer_priority(first, second):
    """When the two disagree, treat the complaint as the more urgent one."""
    if PRIORITY_WEIGHT[first] >= PRIORITY_WEIGHT[second]:
        return first
    return second


def compare_records(records, ai_by_ticket, key, review):
    """One row per ticket with both answers and the final decision."""
    by_id = {}
    for record in records:
        by_id[record["customer_id"]] = record
    rows = []
    for ticket, customer_id in key.items():
        record = by_id[customer_id]
        ai = ai_by_ticket[ticket]
        decision = review.get(ticket, {})
        # A category disagreement keeps the Python value until a person decides.
        final_category = decision.get("final_category") or record["category"]
        final_priority = (decision.get("final_priority")
                          or safer_priority(record["priority"], ai["priority"]))
        rows.append({
            "ticket": ticket,
            "customer_id": customer_id,
            "form_category": record["entered_category"],
            "python_category": record["category"],
            "ai_category": ai["category"],
            "category_match": record["category"] == ai["category"],
            "python_priority": record["priority"],
            "ai_priority": ai["priority"],
            "priority_match": record["priority"] == ai["priority"],
            "final_category": final_category,
            "final_priority": final_priority,
            "theme": decision.get("final_theme") or ai["theme"],
            "summary": ai["summary"],
            "python_words": record["matched_words"],
            "python_reason": record["priority_reason"],
            "note": decision.get("note", ""),
        })
    return rows


def top_issues(rows, how_many):
    """Rank themes by urgent complaints first, then total weight, then count."""
    themes = {}
    for row in rows:
        theme = themes.setdefault(row["theme"], {"theme": row["theme"], "high": 0,
                                                 "weight": 0, "tickets": []})
        theme["weight"] += PRIORITY_WEIGHT[row["final_priority"]]
        theme["tickets"].append(row["ticket"])
        if row["final_priority"] == "High":
            theme["high"] += 1
    ranked = sorted(themes.values(),
                    key=lambda item: (item["high"], item["weight"], len(item["tickets"])),
                    reverse=True)
    return ranked[:how_many]
