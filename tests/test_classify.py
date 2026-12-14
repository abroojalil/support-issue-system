import unittest

from support import classify, stats


class CategoryTests(unittest.TestCase):
    def test_keywords_decide_the_category(self):
        self.assertEqual(classify.classify_category("My parcel is late", "Payment"), "Delivery")

    def test_entered_category_breaks_a_tie(self):
        text = "The parcel charge"
        self.assertEqual(classify.classify_category(text, "Delivery"), "Delivery")
        self.assertEqual(classify.classify_category(text, "Payment"), "Payment")

    def test_no_keyword_falls_back_to_entered_category(self):
        self.assertEqual(classify.classify_category("Hello there", "Account"), "Account")

    def test_no_keyword_and_no_entered_category_is_other(self):
        self.assertEqual(classify.classify_category("Hello there", "Other"), "Other")

    def test_matches_whole_words_only(self):
        # "paid" must not be found inside "repaid"
        self.assertEqual(classify.classify_category("I repaid my friend", "Other"), "Other")


class PriorityTests(unittest.TestCase):
    def test_safety_word_is_high_even_with_low_score(self):
        priority, reason = classify.classify_priority("It started smoking", 2, 4)
        self.assertEqual(priority, "High")
        self.assertIn("smoking", reason)

    def test_score_of_eight_is_high(self):
        self.assertEqual(classify.classify_priority("Hello", 8, 5)[0], "High")

    def test_middle_score_is_moderate(self):
        self.assertEqual(classify.classify_priority("Hello", 5, 5)[0], "Moderate")

    def test_poor_rating_is_moderate(self):
        self.assertEqual(classify.classify_priority("Hello", 2, 2)[0], "Moderate")

    def test_otherwise_low(self):
        self.assertEqual(classify.classify_priority("Hello", 2, 4)[0], "Low")


class StatsTests(unittest.TestCase):
    records = [
        {"category": "Payment", "priority": "High", "customer_rating": 1},
        {"category": "Payment", "priority": "Low", "customer_rating": 4},
        {"category": "Delivery", "priority": "High", "customer_rating": 2},
    ]

    def test_counts_per_category(self):
        self.assertEqual(stats.count_by(self.records, "category"), {"Payment": 2, "Delivery": 1})

    def test_summary_numbers(self):
        summary = stats.calculate_statistics(self.records)
        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["by_priority"], {"High": 2, "Moderate": 0, "Low": 1})
        self.assertEqual(summary["average_rating"], 2.33)

    def test_empty_list_does_not_divide_by_zero(self):
        self.assertEqual(stats.calculate_statistics([])["average_rating"], 0.0)


if __name__ == "__main__":
    unittest.main()
