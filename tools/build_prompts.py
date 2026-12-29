"""Fill the prompt templates with the masked complaint data.

Usage (from the project folder):  python -m tools.build_prompts classify_v1
"""
import json
import sys

from support import classify, loader, privacy

SELECTED_FOR_REPLY = ["T01", "T03", "T04", "T08", "T11", "T17", "T19", "T23"]


def build(name):
    records, _ = loader.load_records("data/customers_raw.csv")
    classify.classify_all(records)
    rows, _ = privacy.build_ai_input(records)
    if name.startswith("replies"):
        chosen = []
        for row in rows:
            if row["ticket"] in SELECTED_FOR_REPLY:
                chosen.append(row)
        rows = chosen
    lines = []
    for row in rows:
        lines.append(json.dumps(row))
    with open(f"prompts/templates/{name}.txt", encoding="utf-8") as file:
        template = file.read()
    text = template.replace("{complaints}", "\n".join(lines))
    with open(f"prompts/{name}.txt", "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
    print(f"prompts/{name}.txt written with {len(rows)} complaints")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    try:
        build(sys.argv[1])
    except (OSError, loader.DataError) as error:
        print(f"Error: {error}")
        sys.exit(1)
