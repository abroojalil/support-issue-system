import unittest
from unittest import mock

from support import ai_checks, pipeline, report


class PipelineTests(unittest.TestCase):
    """Runs the real pipeline on the project data and saved AI answers."""

    @classmethod
    def setUpClass(cls):
        cls.result = pipeline.run()

    def test_counts(self):
        self.assertEqual(len(self.result["records"]), 24)
        self.assertEqual(len(self.result["rejected"]), 5)
        self.assertEqual(sum(self.result["statistics"]["by_priority"].values()), 24)

    def test_every_ticket_has_python_ai_and_final_values(self):
        for row in self.result["comparison"]:
            self.assertIn(row["final_priority"], ["High", "Moderate", "Low"])
            self.assertTrue(row["ai_category"])

    def test_every_difference_has_a_written_explanation(self):
        for row in self.result["comparison"]:
            if not (row["category_match"] and row["priority_match"]):
                self.assertTrue(row["note"], row["ticket"] + " differs but has no note")

    def test_no_names_or_contact_details_reach_the_ai(self):
        sent = " ".join(row["complaint"] for row in self.result["ai_rows"])
        for record in self.result["records"]:
            self.assertNotIn(record["customer_name"], sent)
        self.assertNotIn("@", sent)

    def test_approved_replies_pass_the_promise_check(self):
        for reply in self.result["replies"]:
            self.assertEqual(reply["final_flags"], [], reply["ticket"])

    def test_incomplete_second_ai_run_is_explained(self):
        load = ai_checks.load_answer

        def short_second_run(path):
            answer = load(path)
            if path.endswith("run2.json"):
                answer["complaints"].pop()
            return answer

        with mock.patch.object(ai_checks, "load_answer", short_second_run):
            with self.assertRaisesRegex(ai_checks.AIOutputError, "T24: no answer"):
                pipeline.run()

    def test_blade_nearly_cutting_a_hand_is_high(self):
        record = self.result["records"][7]
        self.assertEqual(record["customer_id"], "C008")
        self.assertEqual(record["priority"], "High")

    def test_report_names_customers_not_ai_tickets(self):
        text = report.to_text(report.build_report(self.result))
        self.assertNotRegex(text, r"\bT\d\d\b")
        self.assertIn("C008", text)

    def test_report_holds_the_required_sections(self):
        text = report.to_text(report.build_report(self.result))
        for heading in ["Total complaints", "Complaints by category", "Priority levels",
                        "Three most critical issues", "Most frequently reported",
                        "AI recommendations", "Improvements to the support process",
                        "Action plan"]:
            self.assertIn(heading, text)


if __name__ == "__main__":
    unittest.main()
