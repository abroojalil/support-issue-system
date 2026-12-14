"""Print records as readable tables and look up one customer."""


def shorten(text, width):
    text = str(text)
    if len(text) <= width:
        return text
    return text[:width - 3] + "..."


def format_table(headers, rows, widths):
    """Build a plain text table with fixed column widths."""
    lines = []
    for row in [headers, None] + rows:
        if row is None:
            parts = []
            for width in widths:
                parts.append("-" * width)
            lines.append("-+-".join(parts))
            continue
        parts = []
        for value, width in zip(row, widths):
            parts.append(shorten(value, width).ljust(width))
        lines.append(" | ".join(parts).rstrip())
    return "\n".join(lines)


def format_records(records):
    headers = ["ID", "Name", "Channel", "Category", "Priority", "Score", "Stars", "Complaint"]
    rows = []
    for r in records:
        rows.append([r["customer_id"], r["customer_name"], r["channel"], r["category"],
                     r["priority"], r["priority_score"], r["customer_rating"], r["clean_text"]])
    return format_table(headers, rows, [4, 15, 12, 16, 8, 5, 5, 60])


def find_record(records, typed_id):
    """Return the record for a typed customer ID, or explain what is wrong."""
    wanted = typed_id.strip().upper()
    if not (wanted.startswith("C") and wanted[1:].isdigit()):
        raise ValueError(f"'{typed_id}' is not a customer ID. Type something like C001.")
    for record in records:
        if record["customer_id"] == wanted:
            return record
    raise ValueError(f"No record with ID {wanted}.")
