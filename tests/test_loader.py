import os
import tempfile
import unittest

from support import loader

HEADER = ("customer_id,customer_name,channel,query_category,complaint_priority,"
          "priority_score,customer_rating,complaint_text\n")


def make_row(**changes):
    row = {
        "customer_id": "C100", "customer_name": "Test Person", "channel": "email",
        "query_category": "payment", "complaint_priority": "high",
        "priority_score": "7", "customer_rating": "2",
        "complaint_text": "I was charged twice.",
    }
    row.update(changes)
    return row


class CleanTextTests(unittest.TestCase):
    def test_removes_extra_spaces_and_repeated_marks(self):
        self.assertEqual(loader.clean_text("  so   late!!!  "), "So late!")

    def test_softens_all_capital_words_but_keeps_first_letter(self):
        self.assertEqual(loader.clean_text("I was CHARGED TWICE"), "I was charged twice")


class ToIntTests(unittest.TestCase):
    def test_converts_text_to_whole_number(self):
        self.assertEqual(loader.to_int(" 7 ", "priority_score", 1, 10), 7)

    def test_rejects_words(self):
        with self.assertRaisesRegex(ValueError, "customer_rating must be a whole number"):
            loader.to_int("five", "customer_rating", 1, 5)

    def test_rejects_out_of_range(self):
        with self.assertRaisesRegex(ValueError, "between 1 and 10"):
            loader.to_int("15", "priority_score", 1, 10)


class BuildRecordTests(unittest.TestCase):
    def test_builds_record_with_converted_types(self):
        record = loader.build_record(make_row(query_category=" product DEFECT "))
        self.assertEqual(record["priority_score"], 7)
        self.assertEqual(record["customer_rating"], 2)
        self.assertEqual(record["entered_category"], "Product Defect")
        self.assertEqual(record["entered_priority"], "High")

    def test_missing_name_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "customer_name is missing"):
            loader.build_record(make_row(customer_name="  "))

    def test_blank_complaint_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "complaint_text is missing"):
            loader.build_record(make_row(complaint_text="     "))


class LoadRecordsTests(unittest.TestCase):
    def write(self, text):
        handle, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(text)
        self.addCleanup(os.remove, path)
        return path

    def test_bad_rows_are_reported_and_good_rows_kept(self):
        path = self.write(HEADER
                          + "C1,A B,email,payment,high,7,2,Charged twice\n"
                          + "C2,C D,email,payment,high,abc,2,Charged twice\n"
                          + "C1,E F,email,payment,high,7,2,Charged twice\n"
                          + "C3,G H\n")
        records, rejected = loader.load_records(path)
        self.assertEqual(len(records), 1)
        self.assertEqual([item["line"] for item in rejected], [3, 4, 5])
        self.assertIn("duplicate", rejected[1]["reason"])

    def test_missing_file_gives_clear_error(self):
        with self.assertRaisesRegex(loader.DataError, "not found"):
            loader.load_records("no_such_file.csv")

    def test_missing_column_gives_clear_error(self):
        path = self.write("customer_id,customer_name\nC1,A\n")
        with self.assertRaisesRegex(loader.DataError, "missing columns"):
            loader.load_records(path)


if __name__ == "__main__":
    unittest.main()
