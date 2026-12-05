import unittest
from unittest.mock import patch
from mannfl_ai.server import context, validate_message, MAX_TEXT


class CompanionTests(unittest.TestCase):
    def test_context_is_read_only_by_default(self):
        data = context()
        self.assertEqual(data["daw"]["connection_status"], "not_connected")
        self.assertFalse(data["capabilities"]["project_modification"])

    def test_context_reports_key_configuration(self):
        with patch("mannfl_ai.server.is_configured", return_value=False):
            self.assertFalse(context()["ai_configured"])
        with patch("mannfl_ai.server.is_configured", return_value=True):
            self.assertTrue(context()["ai_configured"])

    def test_message_is_trimmed(self):
        self.assertEqual(validate_message({"text": " hello "}), ("hello", "default"))

    def test_invalid_messages_rejected(self):
        for message in (" ", 123, "x" * (MAX_TEXT + 1)):
            with self.subTest(message=type(message)), self.assertRaises(ValueError):
                validate_message({"text": message})


if __name__ == "__main__":
    unittest.main()
