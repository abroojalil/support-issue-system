"""Build the management report as a list of (heading, blocks) sections."""
from support.display import format_table


def numbered(items, first_key, ticket_key="tickets"):
    lines = []
    for item in items:
        lines.append(f"{item[first_key]} (tickets {', '.join(item[ticket_key])})")
    return lines


def overview(result):
    stats = result["final_statistics"]
    total = stats["total"]
    high = stats["by_priority"]["High"]
    categories = []
    for name, count in sorted(stats["by_category"].items(), key=lambda p: p[1], reverse=True):
        categories.append([name, str(count), f"{count / total * 100:.0f}%"])
    priorities = []
    for name, count in stats["by_priority"].items():
        priorities.append([name, str(count), f"{count / total * 100:.0f}%"])
    return [
        ("Total complaints", [("text",
            f"{total} complaints were analysed. {high} of them are high priority. "
            f"{len(result['rejected'])} further rows had data errors and were left out. "
            f"The average customer rating was {result['statistics']['average_rating']} out of 5.")]),
        ("Complaints by category", [("table", ["Category", "Count", "Share"], categories)]),
        ("Priority levels", [("table", ["Priority", "Count", "Share"], priorities)]),
    ]


def issues(result):
    top = []
    for number, issue in enumerate(result["top_three"], start=1):
        top.append([str(number), issue["theme"], str(issue["high"]), ", ".join(issue["tickets"])])
    frequent = sorted(result["themes"], key=lambda i: len(i["tickets"]), reverse=True)[:5]
    common = []
    for issue in frequent:
        common.append([issue["theme"], str(len(issue["tickets"])), ", ".join(issue["tickets"])])
    urgent = []
    for row in result["comparison"]:
        if row["final_priority"] == "High":
            urgent.append([row["ticket"], row["customer_id"], row["final_category"],
                           row["summary"]])
    return [
        ("Three most critical issues", [
            ("text", "Ranked by the number of high priority complaints, then by overall "
                     "urgency, then by how many customers reported the theme."),
            ("table", ["Rank", "Issue", "High", "Tickets"], top)]),
        ("Urgent complaints to act on now",
         [("table", ["Ticket", "Customer", "Category", "What happened"], urgent)]),
        ("Most frequently reported issues",
         [("table", ["Issue", "Count", "Tickets"], common)]),
    ]


def advice(result):
    insights = result["insights"]
    plan = []
    for item in result["action_plan"]:
        plan.append([item["concern"], item["action"], item["owner"], item["when"],
                     item["success_measure"], ", ".join(item["tickets"])])
    return [
        ("AI recommendations", [
            ("text", "Produced by the AI from the masked complaints. The ticket numbers were "
                     "checked against the records; owners and timings are suggestions."),
            ("list", numbered(insights["process_recommendations"], "recommendation"))]),
        ("Improvements to the support process",
         [("list", numbered(insights["improvement_areas"], "area"))]),
        ("What customers expect",
         [("list", numbered(insights["customer_expectations"], "expectation"))]),
        ("Action plan", [
            ("text", "Drafted by the AI and then edited after review. Owners and timings "
                     "are proposals for management to confirm."),
            ("table", ["Concern", "Action", "Owner", "When", "Success measure", "Tickets"],
             plan)]),
    ]


def at_a_glance(result):
    stats = result["final_statistics"]
    names = []
    for issue in result["top_three"]:
        names.append(issue["theme"].lower())
    safety = []
    for row in result["comparison"]:
        if row["theme"] == "Unsafe product":
            safety.append(row["ticket"])
    lines = [
        f"{stats['by_priority']['High']} of {stats['total']} complaints are high priority.",
        f"The three most critical issues are {names[0]}, {names[1]} and {names[2]}.",
    ]
    if safety:
        lines.append(f"Act first on the product safety reports: tickets {', '.join(safety)}.")
    return [("At a glance", [("list", lines)])]


def responses(result):
    rows = []
    for reply in result["replies"]:
        rows.append([reply["ticket"], reply["complaint"], reply["final_reply"]])
    return [("Suggested replies for selected complaints", [
        ("text", "AI drafts, checked by the program and reviewed against each complaint. None has been sent, and a staff member must approve each one first."),
        ("table", ["Ticket", "Complaint", "Suggested reply"], rows)])]


def build_report(result):
    return (at_a_glance(result) + overview(result) + issues(result) + advice(result)
            + responses(result))


def to_text(sections):
    """Plain text version for the screen and output folder."""
    parts = []
    for heading, blocks in sections:
        parts.append(f"\n## {heading}")
        for block in blocks:
            if block[0] == "text":
                parts.append(block[1])
            elif block[0] == "list":
                for line in block[1]:
                    parts.append("- " + line)
            else:
                widths = []
                for column, header in enumerate(block[1]):
                    longest = len(header)
                    for row in block[2]:
                        longest = max(longest, len(row[column]))
                    widths.append(min(longest, 70))
                parts.append(format_table(block[1], block[2], widths))
    return "\n".join(parts).strip() + "\n"
