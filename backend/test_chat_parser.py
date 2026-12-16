from django.test import SimpleTestCase

from chat_parser import parse_chat_text


class ChatParserTests(SimpleTestCase):

    def test_bracketed_format(self):
        text = "[13/12/2026, 16:36] Alice: Hello"

        messages = parse_chat_text(text)

        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["sender"], "Alice")
        self.assertEqual(messages[0]["message"], "Hello")

    def test_android_format(self):
        text = "12/13/26, 4:36\u202fPM - Alice: Hello"

        messages = parse_chat_text(text)

        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["sender"], "Alice")
        self.assertEqual(messages[0]["message"], "Hello")

    def test_multiline_message(self):
        text = "12/13/26, 4:36 PM - Alice: Hello\n" "This is a continuation."

        messages = parse_chat_text(text)

        self.assertEqual(len(messages), 1)
        self.assertEqual(
            messages[0]["message"],
            "Hello\nThis is a continuation.",
        )

    def test_media_placeholder(self):
        text = "12/13/26, 4:36 PM - Alice: <Media omitted>"

        self.assertEqual(parse_chat_text(text), [])

    def test_empty_message(self):
        text = "12/13/26, 4:36 PM - Alice: "

        self.assertEqual(parse_chat_text(text), [])

    def test_system_notification(self):
        text = (
            "12/13/26, 4:36 PM - Alice: Hello\n"
            "12/13/26, 4:37 PM - Messages are encrypted.\n"
            "12/13/26, 4:38 PM - Bob: Hey"
        )

        messages = parse_chat_text(text)

        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["message"], "Hello")

    def test_timestamp_with_seconds(self):
        text = "[13/12/2026, 16:36:45] Alice: Hello"

        self.assertEqual(len(parse_chat_text(text)), 1)

    def test_invalid_input(self):
        self.assertEqual(parse_chat_text("Random text"), [])
        self.assertEqual(parse_chat_text(""), [])
