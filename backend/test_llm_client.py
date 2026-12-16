import unittest
from unittest.mock import patch

from llm_client import generate_completion

import os
import httpx


class GenerateCompletionTests(unittest.TestCase):
    @patch("llm_client.LLM_PROVIDER", "ollama")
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

    @patch("llm_client.LLM_PROVIDER", "ollama")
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


@patch.dict(
    os.environ,
    {
        "HOSTED_LLM_URL": "https://example.invalid/chat/completions",
        "HOSTED_LLM_MODEL": "test-model",
        "HOSTED_LLM_API_KEY": "test-key",
    },
)
@patch("llm_client.LLM_PROVIDER", "hosted")
class HostedCompletionTests(unittest.TestCase):

    @patch("llm_client.httpx.post")
    def test_successful_response(self, mock_post):
        messages = [{"role": "user", "content": "Hello"}]

        mock_post.return_value.json.return_value = {
            "choices": [{"message": {"content": "Hello there!"}}]
        }

        result = generate_completion(messages)

        self.assertEqual(result, "Hello there!")
        mock_post.assert_called_once_with(
            "https://example.invalid/chat/completions",
            headers={"Authorization": "Bearer test-key"},
            json={
                "model": "test-model",
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": 256,
            },
            timeout=30.0,
        )
        mock_post.return_value.raise_for_status.assert_called_once()

    @patch("llm_client.httpx.post")
    def test_missing_configuration(self, mock_post):
        with patch.dict(os.environ, {"HOSTED_LLM_API_KEY": ""}):
            with self.assertRaisesRegex(ValueError, "configuration is incomplete"):
                generate_completion([])

        mock_post.assert_not_called()

    @patch("llm_client.httpx.post")
    def test_timeout(self, mock_post):
        mock_post.side_effect = httpx.ReadTimeout("Request timed out")

        with self.assertRaises(httpx.ReadTimeout):
            generate_completion([])

    @patch("llm_client.httpx.post")
    def test_http_error(self, mock_post):
        request = httpx.Request("POST", "https://example.invalid")
        response = httpx.Response(429, request=request)

        mock_post.return_value = response

        with self.assertRaises(httpx.HTTPStatusError):
            generate_completion([])

    @patch("llm_client.httpx.post")
    def test_malformed_response(self, mock_post):
        mock_post.return_value.json.return_value = {}

        with self.assertRaisesRegex(ValueError, "Invalid hosted LLM response"):
            generate_completion([])

    @patch("llm_client.httpx.post")
    def test_invalid_json(self, mock_post):
        mock_post.return_value.json.side_effect = ValueError("Invalid JSON")

        with self.assertRaisesRegex(ValueError, "Invalid hosted LLM response"):
            generate_completion([])

    @patch("llm_client.httpx.post")
    def test_empty_or_invalid_content(self, mock_post):
        for content in ("", "   ", None, 123):
            with self.subTest(content=content):
                mock_post.return_value.json.return_value = {
                    "choices": [{"message": {"content": content}}]
                }

                with self.assertRaisesRegex(ValueError, "empty or invalid content"):
                    generate_completion([])
