"""Create the five Word documents in submission/.  Run:  python -m tools.build_documents"""
import csv
import glob
import os
import subprocess
import sys

from support import pipeline, report
from tools import docx_helpers as word

DATE = "14 December 2026"


def management_report(result):
    doc = word.new_document("Customer Support Management Report",
                            f"Based on {result['statistics']['total']} sample complaints "
                            f"with invented customer data. {DATE}.", landscape=True)
    for heading, blocks in report.build_report(result):
        doc.add_heading(heading, level=1)
        for block in blocks:
            if block[0] == "text":
                paragraph = doc.add_paragraph(block[1])
                paragraph.paragraph_format.keep_with_next = True
            elif block[0] == "list":
                for line in block[1]:
                    doc.add_paragraph(line, style="List Bullet")
            else:
                word.add_table(doc, block[1], block[2])
    doc.save("submission/1_Management_Report.docx")


def run_command(arguments):
    done = subprocess.run([sys.executable] + arguments, capture_output=True, text=True)
    if done.returncode != 0:
        raise SystemExit(f"Command failed: {arguments}\n{done.stdout}{done.stderr}")
    return done.stdout + done.stderr


def implementation(result):
    tests = run_command(["-m", "unittest"])
    count = tests.split("Ran ")[1].split(" ")[0]
    rows = ["| Line | Customer ID | Reason |", "|---|---|---|"]
    for item in result["rejected"]:
        rows.append(f"| {item['line']} | {item['customer_id']} | {item['reason']} |")
    compare = ["| Ticket | Python | AI | Final | Explanation |", "|---|---|---|---|---|"]
    different = 0
    for row in result["comparison"]:
        if not (row["category_match"] and row["priority_match"]):
            different += 1
            compare.append(f"| {row['ticket']} | {row['python_category']}, "
                           f"{row['python_priority']} | {row['ai_category']}, "
                           f"{row['ai_priority']} | {row['final_category']}, "
                           f"{row['final_priority']} | {row['note']} |")
    same = result["consistency"]
    agreed = same["agreed"]
    consistency = (f"Across {same['total']} complaints the two runs gave the same category for "
                   f"{agreed['category']}, the same priority for {agreed['priority']} and the "
                   f"same theme for {agreed['theme']}. Differences: "
                   f"{'; '.join(same['differences']) or 'none'}. Two runs are a small check "
                   f"and do not prove the answers will always match.")
    with open("docs/implementation.md", encoding="utf-8") as file:
        text = file.read()
    for mark, value in [("{rejected_table}", "\n".join(rows)),
                        ("{comparison_table}", "\n".join(compare)),
                        ("{difference_count}", str(different)),
                        ("{test_summary}", f"{count} unit tests, all passing (output below)."),
                        ("{consistency_text}", consistency)]:
        text = text.replace(mark, value)
    doc = word.new_document("Implementation, Workflow and Validation",
                            f"Customer Support and Issue Management System. {DATE}.")
    word.add_markdown(doc, text)
    doc.add_heading("Test run", level=1)
    word.add_code(doc, run_command(["-m", "unittest", "-v"]).replace(os.getcwd(), "."), 7)
    doc.add_heading("Program run: rejected rows and summary", level=1)
    output = run_command(["main.py"])
    start = output.index("ROWS REJECTED")
    end = output.index("MANAGEMENT REPORT")
    word.add_code(doc, output[start:end])
    doc.add_heading("Program run: invalid input at the lookup prompt", level=1)
    done = subprocess.run([sys.executable, "main.py", "--lookup"], input="abc\nC999\nc019\nq\n",
                          capture_output=True, text=True)
    word.add_code(doc, "Typed: abc, C999, c019, q\n\n"
                  + done.stdout[done.stdout.index("Type a customer ID"):], 7)
    doc.save("submission/2_Implementation_Workflow_and_Validation.docx")


def source_code():
    doc = word.new_document("Python Source Code", "Every Python file in the project.")
    files = ["main.py"]
    for folder in ["support", "tools", "tests"]:
        files += sorted(glob.glob(f"{folder}/*.py"))
    for path in files:
        with open(path, encoding="utf-8") as file:
            text = file.read()
        if text.strip():
            doc.add_heading(path.replace("\\", "/"), level=2)
            word.add_code(doc, text, 8)
    doc.save("submission/3_Python_Source_Code.docx")


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.reader(file))


def dataset():
    doc = word.new_document("Customer Dataset: Raw and Processed",
                            "All names, complaints and contact details are invented. The last "
                            "five raw rows are broken on purpose to test error handling.",
                            landscape=True)
    doc.add_heading("Raw data (data/customers_raw.csv)", level=1)
    raw = read_csv("data/customers_raw.csv")
    headers = ["ID", "Name", "Channel", "Category", "Priority", "Score", "Rating", "Complaint"]
    word.add_table(doc, headers, raw[1:], 8)
    processed = read_csv(pipeline.PROCESSED_FILE)
    names = processed[0]
    for title, columns, labels in [
        ("Processed: cleaned text", ["ticket", "customer_id", "customer_name", "channel",
                                     "priority_score", "customer_rating", "clean_text"],
         ["Ticket", "ID", "Name", "Channel", "Score", "Rating", "Cleaned complaint"]),
        ("Processed: classification", ["ticket", "form_category", "python_category",
                                       "ai_category", "final_category", "form_priority",
                                       "python_priority", "ai_priority", "final_priority"],
         ["Ticket", "Form category", "Python category", "AI category", "Final category",
          "Form priority", "Python priority", "AI priority", "Final priority"])]:
        doc.add_heading(title, level=1)
        rows = []
        for line in processed[1:]:
            rows.append([line[names.index(column)] for column in columns])
        word.add_table(doc, labels, rows, 8)
    doc.save("submission/4_Dataset_Raw_and_Processed.docx")


RUNS = [
    ("classify_v1", ["classify_v1.md"], "First attempt: one plain sentence."),
    ("classify_v2", ["classify_v2_run1.json", "classify_v2_run2.json"],
     "Refined: fixed lists, definitions, evidence quotes, no guessing. Run twice; the first "
     "run is the one used."),
    ("insights", ["insights.json"], "Recurring concerns, expectations and recommendations."),
    ("replies_v1", ["replies_v1.json"], "First reply prompt."),
    ("replies_v2", ["replies_v2.json"], "Refined reply prompt with limits on promises."),
]


def prompts_and_outputs():
    doc = word.new_document("AI Prompts and Outputs",
                            f"Claude (claude-sonnet-5-5), {DATE}. Each prompt was given to a new "
                            "helper agent in Claude Code. Prompts and answers are unedited. "
                            "Answers contain errors; see the validation section of document 2.")
    for name, outputs, note in RUNS:
        doc.add_heading(name, level=1)
        doc.add_paragraph(note)
        doc.add_heading("Prompt", level=2)
        with open(f"prompts/{name}.txt", encoding="utf-8") as file:
            word.add_code(doc, file.read(), 7.5)
        for output in outputs:
            doc.add_heading(f"Output: {output}", level=2)
            with open(f"ai_outputs/{output}", encoding="utf-8") as file:
                word.add_code(doc, file.read(), 7.5)
    doc.save("submission/5_AI_Prompts_and_Outputs.docx")


def main():
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    os.makedirs("submission", exist_ok=True)
    result = pipeline.run()
    pipeline.save_processed(result)
    management_report(result)
    implementation(result)
    source_code()
    dataset()
    prompts_and_outputs()
    for path in sorted(glob.glob("submission/*.docx")):
        print(f"{path}  {os.path.getsize(path) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
