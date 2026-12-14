import unittest

from support import display


class DisplayTests(unittest.TestCase):
    def test_table_lines_up_columns_and_shortens_long_text(self):
        table = display.format_table(["ID", "Text"], [["C1", "x" * 80]], [4, 10])
        lines = table.split("\n")
        self.assertEqual(lines[0], "ID   | Text")
        self.assertEqual(lines[2], "C1   | xxxxxxx...")

    def test_lookup_finds_a_record_whatever_the_case(self):
        records = [{"customer_id": "C001"}]
        self.assertEqual(display.find_record(records, " c001 "), records[0])

    def test_lookup_rejects_bad_input(self):
        with self.assertRaisesRegex(ValueError, "like C001"):
            display.find_record([], "hello")
        with self.assertRaisesRegex(ValueError, "No record"):
            display.find_record([], "C999")


if __name__ == "__main__":
    unittest.main()
