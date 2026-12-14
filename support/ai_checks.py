"""Read saved AI answers and check them against the original complaints."""
import json
import re

from support.loader import CATEGORIES, PRIORITIES

THEMES = [
    "Wrong or unauthorised charge", "Refund, discount or invoice problem", "Checkout failure",
    "Late or missing delivery", "Delivery handling or wrong item", "Unsafe product",
    "Damaged or faulty product", "Poor or inconsistent support", "Account security or access",
    "Account settings and emails", "General request or feedback",
]

RISKY_PHRASES = {
    "claims money is already returned or promises it": r"(have|has been|been) refunded|will (be )?refund",
    "promises a time limit": r"within \d+|in \d+ (hours?|days?|weeks?)|by (tomorrow|monday|friday)",
    "offers compensation or something free": r"compensat|free of charge|voucher|store credit",
    "promises an outcome": r"guarantee|will (send|ship) (you )?a replacement|will be replaced",
    "promises a remedy": r"\b(we will|we'll|i will|i'll)\b[^.!?]*\b(refund|replace|replacement|cancel)",
    "gives legal or first aid advice": r"entitled to|legally|for \d+ minutes",
}


class AIOutputError(Exception):
    """A saved AI answer is missing or cannot be read."""


def load_answer(path):
    """Return the JSON object found in a saved AI answer."""
    try:
        with open(path, encoding="utf-8") as file:
            text = file.read()
    except FileNotFoundError:
        raise AIOutputError(f"AI output not found: {path}")
    start = text.find("{")
    end = text.rfind("}")
    try:
        return json.loads(text[start:end + 1])
    except ValueError:
        raise AIOutputError(f"{path} has no readable JSON")


def check_classification(items, rows):
    """List every problem: missing tickets, made-up values, quotes that do not exist."""
    complaints = {}
    for row in rows:
        complaints[row["ticket"]] = row["complaint"]
    problems = []
    seen = []
    for item in items:
        ticket = item.get("ticket", "?")
        if ticket not in complaints:
            problems.append(f"{ticket}: unknown ticket")
            continue
        if ticket in seen:
            problems.append(f"{ticket}: answered twice")
        seen.append(ticket)
        for field, allowed in [("category", CATEGORIES), ("priority", PRIORITIES),
                               ("theme", THEMES)]:
            if item.get(field) not in allowed:
                problems.append(f"{ticket}: {field} '{item.get(field)}' is not allowed")
        evidence = item.get("evidence", "").strip().lower()
        if not evidence or evidence not in complaints[ticket].lower():
            problems.append(f"{ticket}: evidence is not in the complaint")
    for ticket in complaints:
        if ticket not in seen:
            problems.append(f"{ticket}: no answer")
    return problems


def check_reply(reply, complaint):
    """Flag wording a person must check before the reply goes to a customer."""
    flags = []
    for meaning, pattern in RISKY_PHRASES.items():
        match = re.search(pattern, reply, re.IGNORECASE)
        if match and match.group(0).lower() not in complaint.lower():
            flags.append(f"{meaning}: '{match.group(0)}'")
    return flags


def check_ticket_references(insights, rows):
    """Every ticket number the AI cites must exist."""
    known = []
    for row in rows:
        known.append(row["ticket"])
    problems = []
    for section, items in insights.items():
        for item in items:
            for ticket in item.get("tickets", []):
                if ticket not in known:
                    problems.append(f"{section}: unknown ticket {ticket}")
    return problems
