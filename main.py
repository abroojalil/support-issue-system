"""Customer Support and Issue Management System.

python main.py            process the data and print records, summary and report
python main.py --lookup   also look up customers by ID
python main.py --live     also ask the Claude API again (needs your own API key)
"""
import os
import sys

from support import ai_checks, display, live, loader, pipeline, report


def lookup_loop(result):
    print("\nType a customer ID (for example C001), or q to quit.")
    while True:
        try:
            typed = input("Customer ID: ")
            if typed.strip().lower() == "q":
                return
            record = display.find_record(result["records"], typed)
            print(display.format_records([record]))
            print("Priority reason:", record["priority_reason"])
        except ValueError as error:
            print(error)
        except (EOFError, KeyboardInterrupt):
            print()
            return


def main(arguments):
    for option in arguments:
        if option not in ("--lookup", "--live"):
            print(f"Unknown option: {option}\n{__doc__}")
            return 2
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    try:
        result = pipeline.run()
        print("CUSTOMER RECORDS\n")
        print(display.format_records(result["records"]))
        print("\nROWS REJECTED BECAUSE OF DATA ERRORS\n")
        for item in result["rejected"]:
            print(f"  line {item['line']} ({item['customer_id']}): {item['reason']}")
        stats = result["statistics"]
        print("\nPYTHON SUMMARY (before AI comparison)")
        print(f"  Total: {stats['total']}   Average rating: {stats['average_rating']}")
        print(f"  By category: {stats['by_category']}")
        print(f"  By priority: {stats['by_priority']}")
        text = report.to_text(report.build_report(result))
        print("\nMANAGEMENT REPORT\n")
        print(text)
        pipeline.save_processed(result)
        os.makedirs("output", exist_ok=True)
        with open("output/management_report.txt", "w", encoding="utf-8") as file:
            file.write(text)
        print(f"Saved {pipeline.PROCESSED_FILE} and output/management_report.txt")
    except (loader.DataError, ai_checks.AIOutputError) as error:
        print(f"Error: {error}")
        return 1
    except OSError as error:
        print(f"Could not write a file: {error}")
        return 1
    except Exception as error:  # last safety net so the user never sees a crash dump
        print(f"Unexpected error: {type(error).__name__}: {error}")
        return 1
    status = 0
    if "--live" in arguments:
        print("\nCalling the Claude API with masked complaints. This may take a few minutes "
              "and is charged to your API account.")
        try:
            print(live.run(result))
        except (live.LiveError, ai_checks.AIOutputError) as error:
            print(f"Live mode failed: {error}\nThe saved results above are not affected.")
            status = 1
        except OSError as error:
            print(f"Live mode could not use a file: {error}")
            status = 1
    if "--lookup" in arguments:
        lookup_loop(result)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
