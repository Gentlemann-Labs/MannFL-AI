import unittest
from mannfl_ai.server import context, validate_message


class CompanionTests(unittest.TestCase):
    def test_context_is_read_only_by_default(self):
        data = context()
        self.assertEqual(data["daw"]["connection_status"], "not_connected")
        self.assertFalse(data["capabilities"]["project_modification"])

    def test_message_is_trimmed(self):
        self.assertEqual(validate_message({"text": " hello "}), "hello")

    def test_empty_message_rejected(self):
        with self.assertRaises(ValueError):
            validate_message({"text": " "})

    def test_non_string_rejected(self):
        with self.assertRaises(ValueError):
            validate_message({"text": 123})

    def test_long_message_rejected(self):
        with self.assertRaises(ValueError):
            validate_message({"text": "x" * 2001})


if __name__ == "__main__":
    unittest.main()
