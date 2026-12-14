import unittest
from unittest.mock import patch

from llm_client import generate_completion


class GenerateCompletionTests(unittest.TestCase):
    @patch("llm_client.chat")
    def test_uses_ollama_configuration_and_extracts_content(self, mock_chat):
        messages = [{"role": "user", "content": "Hello"}]
        mock_chat.return_value.message.content = "  Hi there!  "

        with patch("llm_client.MODEL_NAME", "test-model"):
            result = generate_completion(messages)

        self.assertEqual(result, "  Hi there!  ")
        mock_chat.assert_called_once_with(
            model="test-model",
            messages=messages,
            options={"temperature": 0.2},
        )

    @patch("llm_client.chat", side_effect=RuntimeError("Ollama unavailable"))
    def test_propagates_ollama_errors(self, mock_chat):
        with self.assertRaisesRegex(RuntimeError, "Ollama unavailable"):
            generate_completion([])

        mock_chat.assert_called_once()

    @patch("llm_client.LLM_PROVIDER", "ollama")
    @patch("llm_client.generate_ollama_completion")
    def test_selects_ollama_provider(self, mock_generate):
        messages = [{"role": "user", "content": "Hello"}]
        mock_generate.return_value = "Hello there"

        result = generate_completion(messages)

        self.assertEqual(result, "Hello there")
        mock_generate.assert_called_once_with(messages)

    @patch("llm_client.LLM_PROVIDER", "invalid")
    @patch("llm_client.chat")
    def test_rejects_unsupported_provider(self, mock_chat):
        with self.assertRaisesRegex(ValueError, "Unsupported LLM provider"):
            generate_completion([])

        mock_chat.assert_not_called()
