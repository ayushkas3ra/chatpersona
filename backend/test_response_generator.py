import json
import unittest

from unittest.mock import patch

from response_generator import build_messages, generate_persona_response, SYSTEM_PROMPT


class BuildMessagesTests(unittest.TestCase):
    def setUp(self):
        self.profile = {"average_words_per_message": 5}

        self.history = [
            {"role": "user", "content": "Hey!"},
            {"role": "assistant", "content": "Hello"},
        ]

        self.memories = ["I love programming"]

        self.messages = build_messages(
            user_message="How are you?",
            personality_profile=self.profile,
            history=self.history,
            relevant_memories=self.memories,
        )

    def test_system_prompt(self):
        self.assertEqual(self.messages[0]["role"], "system")

        self.assertEqual(self.messages[0]["content"], SYSTEM_PROMPT)

    def test_context_message(self):
        context_message = self.messages[1]

        self.assertEqual(context_message["role"], "user")

        content = context_message["content"]

        json_content = content.split("\n\n", 1)[1]

        context = json.loads(json_content)

        self.assertEqual(context["communication_profile"], self.profile)

        self.assertEqual(context["retrieved_memories"], self.memories)

    def test_history_preserved(self):
        self.assertEqual(self.messages[2:-1], self.history)

    def test_current_message(self):
        self.assertEqual(self.messages[-1], {"role": "user", "content": "How are you?"})


class GenerateResponseTests(unittest.TestCase):
    def setUp(self):
        self.arguments = {
            "user_message": "Hello!",
            "personality_profile": {},
            "history": [],
            "persona_id": 1,
        }

    @patch("response_generator.generate_completion")
    @patch("response_generator.search_semantic_memory")
    def test_successful_response(self, mock_search, mock_generate_completion):
        mock_search.return_value = []

        mock_generate_completion.return_value = "Hey!"

        result = generate_persona_response(**self.arguments)

        self.assertEqual(result, "Hey!")

        mock_search.assert_called_once_with(
            question="Hello!", persona_id=1, n_results=3
        )

        mock_generate_completion.assert_called_once()

    @patch("response_generator.generate_completion")
    @patch("response_generator.search_semantic_memory")
    def test_memory_failure(self, mock_search, mock_generate_completion):
        mock_search.side_effect = RuntimeError("Memory unavailable")

        mock_generate_completion.return_value = "Hello!"

        with self.assertLogs("response_generator", level="ERROR"):
            result = generate_persona_response(**self.arguments)

        self.assertEqual(result, "Hello!")

        mock_generate_completion.assert_called_once()

    @patch("response_generator.generate_completion")
    @patch("response_generator.search_semantic_memory")
    def test_empty_response(self, mock_search, mock_generate_completion):
        mock_search.return_value = []
        mock_generate_completion.return_value = "   "

        with self.assertRaises(ValueError):
            generate_persona_response(**self.arguments)

    @patch("response_generator.generate_completion")
    @patch("response_generator.search_semantic_memory")
    def test_empty_user_message(self, mock_search, mock_generate_completion):
        self.arguments["user_message"] = "   "

        with self.assertRaises(ValueError):
            generate_persona_response(**self.arguments)

        mock_search.assert_not_called()
        mock_generate_completion.assert_not_called()

    @patch("response_generator.generate_completion")
    @patch("response_generator.search_semantic_memory")
    def test_inference_failure(self, mock_search, mock_generate_completion):
        mock_search.return_value = []

        mock_generate_completion.side_effect = RuntimeError("Ollama unavailable")

        with self.assertRaises(RuntimeError):
            generate_persona_response(**self.arguments)

    @patch("response_generator.generate_completion")
    @patch("response_generator.search_semantic_memory")
    def test_passes_complete_context_to_provider(self, mock_search, mock_generate):
        mock_search.return_value = ["I enjoy programming"]
        mock_generate.return_value = "  Hello there!  "

        self.arguments["personality_profile"] = {"average_words_per_message": 5}

        self.arguments["history"] = [
            {"role": "user", "content": "Hey"},
            {"role": "assistant", "content": "Hi"},
        ]

        result = generate_persona_response(**self.arguments)

        expected_messages = build_messages(
            user_message=self.arguments["user_message"],
            personality_profile=self.arguments["personality_profile"],
            history=self.arguments["history"],
            relevant_memories=["I enjoy programming"],
        )

        mock_generate.assert_called_once_with(expected_messages)

        self.assertEqual(result, "Hello there!")
