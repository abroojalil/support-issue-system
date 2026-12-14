"""Remove personal details before any text is sent to an AI tool."""
import re


def mask_text(text, names):
    """Hide emails, phone numbers, card digits and known customer names."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]*\w", "[email]", text)
    text = re.sub(r"(?i)(card ending\s*)\d+", r"\1[digits]", text)
    text = re.sub(r"\+?\d(?:[\s-]?\d){6,}", "[number]", text)  # 7 or more digits
    for name in names:
        parts = [name] + name.split()
        for part in parts:
            if len(part) >= 3:
                text = re.sub(rf"(?i)\b{re.escape(part)}\b", "[name]", text)
    return text


def build_ai_input(records):
    """Return (rows safe to send to AI, private key from ticket to customer ID)."""
    names = []
    for record in records:
        names.append(record["customer_name"])
    rows = []
    key = {}
    for number, record in enumerate(records, start=1):
        ticket = f"T{number:02d}"
        rows.append({"ticket": ticket, "channel": record["channel"],
                     "complaint": mask_text(record["clean_text"], names)})
        key[ticket] = record["customer_id"]
    return rows, key
