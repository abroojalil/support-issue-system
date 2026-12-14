import os
import tempfile
import unittest

from support import ai_checks, compare

ROWS = [{"ticket": "T01", "complaint": "I was charged twice."},
        {"ticket": "T02", "complaint": "My parcel is late."}]


def answer(ticket, **changes):
    item = {"ticket": ticket, "category": "Payment", "priority": "High",
            "theme": "Wrong or unauthorised charge", "summary": "s", "expectation": "e",
            "evidence": "charged twice"}
    item.update(changes)
    return item


class LoadAnswerTests(unittest.TestCase):
    def write(self, text):
        handle, path = tempfile.mkstemp(suffix=".md")
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(text)
        self.addCleanup(os.remove, path)
        return path

    def test_reads_json_inside_a_code_fence(self):
        path = self.write('Here:\n```json\n{"complaints": []}\n```\n')
        self.assertEqual(ai_checks.load_answer(path), {"complaints": []})

    def test_text_without_json_is_an_error(self):
        with self.assertRaisesRegex(ai_checks.AIOutputError, "no readable JSON"):
            ai_checks.load_answer(self.write("Sorry, I cannot."))

    def test_missing_file_is_an_error(self):
        with self.assertRaisesRegex(ai_checks.AIOutputError, "not found"):
            ai_checks.load_answer("nothing_here.md")


class CheckClassificationTests(unittest.TestCase):
    def test_good_answer_has_no_problems(self):
        items = [answer("T01"), answer("T02", evidence="parcel is late",
                                       category="Delivery", theme="Late or missing delivery")]
        self.assertEqual(ai_checks.check_classification(items, ROWS), [])

    def test_finds_missing_unknown_and_invented_values(self):
        items = [answer("T01", category="Billing", evidence="stole my money"), answer("T09")]
        problems = " | ".join(ai_checks.check_classification(items, ROWS))
        self.assertIn("T01: category 'Billing' is not allowed", problems)
        self.assertIn("T01: evidence is not in the complaint", problems)
        self.assertIn("T09: unknown ticket", problems)
        self.assertIn("T02: no answer", problems)


class CheckReplyTests(unittest.TestCase):
    def test_flags_promises(self):
        text = "We have refunded you and you will get it within 3 days."
        flags = ai_checks.check_reply(text, "I was charged twice.")
        self.assertEqual(len(flags), 2)

    def test_careful_reply_passes(self):
        text = "I am sorry. We will check the two payments and update you."
        self.assertEqual(ai_checks.check_reply(text, "I was charged twice."), [])


    def test_flags_a_remedy_promise_found_in_first_drafts(self):
        text = "We will contact you about collection and a refund or replacement."
        self.assertTrue(ai_checks.check_reply(text, "The blade came loose."))

    def test_flags_legal_and_first_aid_advice(self):
        self.assertTrue(ai_checks.check_reply("You are entitled to complain.", "x"))
        self.assertTrue(ai_checks.check_reply("Cool it under water for 20 minutes.", "x"))


class ReferenceTests(unittest.TestCase):
    def test_reports_ticket_numbers_that_do_not_exist(self):
        insights = {"recurring_concerns": [{"concern": "c", "tickets": ["T01", "T99"]}]}
        self.assertEqual(ai_checks.check_ticket_references(insights, ROWS),
                         ["recurring_concerns: unknown ticket T99"])


class CompareTests(unittest.TestCase):
    def test_marks_differences_and_picks_safer_priority(self):
        record = {"customer_id": "C1", "category": "Payment", "priority": "Moderate",
                  "entered_category": "Payment", "matched_words": {"Payment": ["paid"]},
                  "priority_reason": "score 6"}
        ai = {"T01": answer("T01", category="Delivery")}
        row = compare.compare_records([record], ai, {"T01": "C1"}, {})[0]
        self.assertFalse(row["category_match"])
        self.assertFalse(row["priority_match"])
        self.assertEqual(row["final_priority"], "High")

    def test_review_note_overrides_both(self):
        record = {"customer_id": "C1", "category": "Payment", "priority": "Moderate",
                  "entered_category": "Payment", "matched_words": {}, "priority_reason": "r"}
        review = {"T01": {"final_category": "Delivery", "final_priority": "Low", "note": "n"}}
        row = compare.compare_records([record], {"T01": answer("T01")}, {"T01": "C1"}, review)[0]
        self.assertEqual((row["final_category"], row["final_priority"]), ("Delivery", "Low"))

    def test_review_note_can_move_the_theme(self):
        record = {"customer_id": "C1", "category": "Payment", "priority": "Low",
                  "entered_category": "Payment", "matched_words": {}, "priority_reason": "r"}
        review = {"T01": {"final_theme": "Late or missing delivery", "note": "n"}}
        row = compare.compare_records([record], {"T01": answer("T01")}, {"T01": "C1"}, review)[0]
        self.assertEqual(row["theme"], "Late or missing delivery")

    def test_top_issues_put_urgent_themes_first(self):
        rows = [{"theme": "A", "final_priority": "Low", "ticket": "T1"},
                {"theme": "A", "final_priority": "Low", "ticket": "T2"},
                {"theme": "A", "final_priority": "Low", "ticket": "T3"},
                {"theme": "B", "final_priority": "High", "ticket": "T4"}]
        top = compare.top_issues(rows, 3)
        self.assertEqual([issue["theme"] for issue in top], ["B", "A"])
        self.assertEqual(top[1]["tickets"], ["T1", "T2", "T3"])


if __name__ == "__main__":
    unittest.main()
