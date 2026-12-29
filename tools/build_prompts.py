"""Fill the prompt templates with the masked complaint data.

Usage (from the project folder):  python -m tools.build_prompts classify_v1
"""
import sys

from support import classify, live, loader, privacy


def build(name):
    records, _ = loader.load_records("data/customers_raw.csv")
    classify.classify_all(records)
    rows, _ = privacy.build_ai_input(records)
    text = live.build_prompt(name, rows)
    with open(f"prompts/{name}.txt", "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
    print(f"prompts/{name}.txt written")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    try:
        build(sys.argv[1])
    except (OSError, loader.DataError) as error:
        print(f"Error: {error}")
        sys.exit(1)
