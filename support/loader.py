"""Load the customer CSV file, clean the text and convert data types."""
import csv
import re

CATEGORIES = ["Payment", "Delivery", "Product Defect", "Customer Service", "Account", "Other"]
PRIORITIES = ["High", "Moderate", "Low"]
REQUIRED_COLUMNS = ["customer_id", "customer_name", "channel", "query_category",
                    "complaint_priority", "priority_score", "customer_rating", "complaint_text"]


class DataError(Exception):
    """The whole file cannot be used."""


def clean_text(text):
    """Tidy a complaint: spaces, repeated punctuation and SHOUTING."""
    words = []
    for word in text.strip().split():
        if len(word) > 1 and word.isupper():
            word = word.lower()
        words.append(word)
    cleaned = " ".join(words)
    cleaned = re.sub(r"([!?.])\1+", r"\1", cleaned)  # "!!!" becomes "!"
    if cleaned:
        cleaned = cleaned[0].upper() + cleaned[1:]
    return cleaned


def to_int(value, field, low, high):
    """Turn text into a whole number inside the range low..high."""
    try:
        number = int(value.strip())
    except ValueError:
        raise ValueError(f"{field} must be a whole number, got '{value}'")
    if number < low or number > high:
        raise ValueError(f"{field} must be between {low} and {high}, got {number}")
    return number


def normalise_category(text):
    """Match the category typed on the form to one of our categories."""
    wanted = text.strip().lower()
    for category in CATEGORIES:
        if category.lower() == wanted:
            return category
    return "Other"


def build_record(row):
    """Check one CSV row and return it as a dictionary with proper types."""
    for column in REQUIRED_COLUMNS:
        if row.get(column) is None or row[column].strip() == "":
            raise ValueError(f"{column} is missing")

    entered_priority = row["complaint_priority"].strip().capitalize()
    if entered_priority not in PRIORITIES:
        raise ValueError(f"complaint_priority must be High, Moderate or Low, "
                         f"got '{row['complaint_priority']}'")

    return {
        "customer_id": row["customer_id"].strip().upper(),
        "customer_name": row["customer_name"].strip().title(),
        "channel": row["channel"].strip().lower(),
        "entered_category": normalise_category(row["query_category"]),
        "entered_priority": entered_priority,
        "priority_score": to_int(row["priority_score"], "priority_score", 1, 10),
        "customer_rating": to_int(row["customer_rating"], "customer_rating", 1, 5),
        "complaint_text": row["complaint_text"],
        "clean_text": clean_text(row["complaint_text"]),
    }


def load_records(path):
    """Read the file. Bad rows are listed in 'rejected' instead of stopping the program."""
    records = []
    rejected = []
    seen_ids = set()
    try:
        with open(path, newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            columns = reader.fieldnames or []
            missing = []
            for column in REQUIRED_COLUMNS:
                if column not in columns:
                    missing.append(column)
            if missing:
                raise DataError(f"{path} has missing columns: {', '.join(missing)}")

            for row in reader:
                try:
                    record = build_record(row)
                    if record["customer_id"] in seen_ids:
                        raise ValueError(f"duplicate customer_id {record['customer_id']}")
                    seen_ids.add(record["customer_id"])
                    records.append(record)
                except ValueError as error:
                    rejected.append({"line": reader.line_num,
                                     "customer_id": row.get("customer_id") or "?",
                                     "reason": str(error)})
    except FileNotFoundError:
        raise DataError(f"Data file not found: {path}")
    except (PermissionError, UnicodeDecodeError, csv.Error) as error:
        raise DataError(f"Could not read {path}: {error}")
    return records, rejected
