"""The whole workflow: load -> classify -> mask -> read AI answers -> check -> compare."""
import csv
import json

from support import ai_checks, classify, compare, loader, privacy, stats

RAW_FILE = "data/customers_raw.csv"
PROCESSED_FILE = "data/customers_processed.csv"


def read_json(path):
    try:
        with open(path, encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError) as error:
        raise loader.DataError(f"Cannot read {path}: {error}")


def by_ticket(items):
    result = {}
    for item in items:
        result[item["ticket"]] = item
    return result


def check_replies(rows):
    """Run the promise check on the AI draft and on the reply a person approved."""
    complaints = by_ticket(rows)
    drafts = by_ticket(ai_checks.load_answer("ai_outputs/replies_v2.json")["replies"])
    first = by_ticket(ai_checks.load_answer("ai_outputs/replies_v1.json")["replies"])
    review = read_json("data/reply_review.json")
    replies = []
    for ticket, draft in drafts.items():
        decision = review[ticket]
        final = decision.get("edited_reply") or draft["reply"]
        complaint = complaints[ticket]["complaint"]
        replies.append({
            "ticket": ticket,
            "complaint": complaint,
            "v1_flags": ai_checks.check_reply(first[ticket]["reply"], complaint),
            "draft_flags": ai_checks.check_reply(draft["reply"], complaint),
            "final_flags": ai_checks.check_reply(final, complaint),
            "final_reply": final,
            "reviewer_note": decision["note"],
        })
    return replies


def consistency(first, second, rows):
    """How often did two separate AI runs of the same prompt agree?"""
    agreed = {"category": 0, "priority": 0, "theme": 0}
    differences = []
    for row in rows:
        ticket = row["ticket"]
        for field in agreed:
            if first[ticket][field] == second[ticket][field]:
                agreed[field] += 1
            else:
                differences.append(f"{ticket} {field}: {first[ticket][field]} / "
                                   f"{second[ticket][field]}")
    return {"total": len(rows), "agreed": agreed, "differences": differences}


def run(raw_file=RAW_FILE):
    records, rejected = loader.load_records(raw_file)
    classify.classify_all(records)
    ai_rows, key = privacy.build_ai_input(records)

    run1 = ai_checks.load_answer("ai_outputs/classify_v2_run1.json")["complaints"]
    run2 = ai_checks.load_answer("ai_outputs/classify_v2_run2.json")["complaints"]
    for number, answer in enumerate([run1, run2], start=1):
        problems = ai_checks.check_classification(answer, ai_rows)
        if problems:
            raise ai_checks.AIOutputError(f"AI answer (run {number}) failed checks: "
                                          + "; ".join(problems))

    insights = ai_checks.load_answer("ai_outputs/insights.json")
    problems = ai_checks.check_ticket_references(insights, ai_rows)
    if problems:
        raise ai_checks.AIOutputError("AI insights failed checks: " + "; ".join(problems))

    review = read_json("data/review_notes.json")
    comparison = compare.compare_records(records, by_ticket(run1), key, review)
    ratings = {}
    for record in records:
        ratings[record["customer_id"]] = record["customer_rating"]
    final_records = []
    for row in comparison:
        final_records.append({"category": row["final_category"],
                              "priority": row["final_priority"],
                              "customer_rating": ratings[row["customer_id"]]})
    final = stats.calculate_statistics(final_records)

    return {
        "records": records,
        "rejected": rejected,
        "ai_rows": ai_rows,
        "key": key,
        "statistics": stats.calculate_statistics(records),
        "final_statistics": final,
        "comparison": comparison,
        "top_three": compare.top_issues(comparison, 3),
        "themes": compare.top_issues(comparison, len(ai_checks.THEMES)),
        "insights": insights,
        "action_plan": read_json("data/action_plan.json"),
        "consistency": consistency(by_ticket(run1), by_ticket(run2), ai_rows),
        "replies": check_replies(ai_rows),
    }


def save_processed(result, path=PROCESSED_FILE):
    """Write the cleaned and classified data next to the raw file."""
    columns = ["ticket", "customer_id", "customer_name", "channel", "form_category",
               "python_category", "ai_category", "final_category", "form_priority",
               "python_priority", "ai_priority", "final_priority", "priority_score",
               "customer_rating", "clean_text"]
    records = {}
    for record in result["records"]:
        records[record["customer_id"]] = record
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        for row in result["comparison"]:
            record = records[row["customer_id"]]
            line = {"form_priority": record["entered_priority"]}
            for column in columns:
                if column in row:
                    line[column] = row[column]
                elif column in record:
                    line[column] = record[column]
            writer.writerow(line)
