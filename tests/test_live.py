"""Live mode with a stand-in for the AI, so no key or internet is needed."""
import json
import tempfile
import unittest

from support import ai_checks, live, pipeline


def read(path):
    with open(path, encoding="utf-8") as file:
        return file.read()


SAVED = {name: read(path) for name, path in [
    ("classify_v2", "ai_outputs/classify_v2_run1.json"),
    ("insights", "ai_outputs/insights.json"),
    ("replies_v2", "ai_outputs/replies_v2.json")]}


class LiveTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.result = pipeline.run()

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.sent = []

    def ask_with(self, answers):
        def ask(prompt):
            self.sent.append(prompt)
            return list(answers.values())[len(self.sent) - 1]
        return ask

    def test_prompts_are_the_saved_ones(self):
        for name in SAVED:
            self.assertEqual(live.build_prompt(name, self.result["ai_rows"]),
                             read(f"prompts/{name}.txt"), name)

    def test_good_answers_are_checked_compared_and_saved(self):
        text = live.run(self.result, self.ask_with(SAVED), self.folder)
        self.assertEqual(len(self.sent), 3)
        self.assertIn("NOT reviewed", text)
        self.assertIn("same category for 24", text)
        self.assertIn("T23", text)
        self.assertEqual(read(f"{self.folder}/insights.json"), SAVED["insights"])

    def test_answer_failing_the_checks_is_rejected(self):
        short = json.loads(SAVED["classify_v2"])
        short["complaints"].pop()
        answers = dict(SAVED, classify_v2=json.dumps(short))
        with self.assertRaisesRegex(ai_checks.AIOutputError, "T24: no answer"):
            live.run(self.result, self.ask_with(answers), self.folder)

    def test_wrong_shape_is_explained(self):
        answers = dict(SAVED, classify_v2='{"something": 1}')
        with self.assertRaisesRegex(ai_checks.AIOutputError, "expected form"):
            live.run(self.result, self.ask_with(answers), self.folder)

    def test_reply_for_the_wrong_tickets_is_rejected(self):
        answers = dict(SAVED, replies_v2='{"replies": [{"ticket": "T99", "reply": "Hi"}]}')
        with self.assertRaisesRegex(ai_checks.AIOutputError, "tickets"):
            live.run(self.result, self.ask_with(answers), self.folder)


if __name__ == "__main__":
    unittest.main()
