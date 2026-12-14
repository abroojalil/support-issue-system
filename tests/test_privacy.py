import unittest

from support import privacy


class MaskTests(unittest.TestCase):
    def test_masks_email_phone_and_card_digits(self):
        text = "Mail a.b@example.com or call 0300 555 0142. Card ending 4471."
        masked = privacy.mask_text(text, [])
        self.assertNotIn("example.com", masked)
        self.assertNotIn("0142", masked)
        self.assertNotIn("4471", masked)

    def test_keeps_ordinary_numbers(self):
        self.assertEqual(privacy.mask_text("I waited 45 minutes", []), "I waited 45 minutes")

    def test_masks_customer_names(self):
        masked = privacy.mask_text("My name is Emma Wilson. Emma.", ["Emma Wilson"])
        self.assertNotIn("Emma", masked)
        self.assertNotIn("Wilson", masked)

    def test_ai_input_has_tickets_and_no_identity(self):
        records = [{"customer_id": "C9", "customer_name": "Sara Lee", "channel": "chat",
                    "clean_text": "Sara here, parcel late"}]
        rows, key = privacy.build_ai_input(records)
        self.assertEqual(rows, [{"ticket": "T01", "channel": "chat",
                                 "complaint": "[name] here, parcel late"}])
        self.assertEqual(key, {"T01": "C9"})


if __name__ == "__main__":
    unittest.main()
