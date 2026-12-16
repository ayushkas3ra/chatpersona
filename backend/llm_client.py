import os

from dotenv import load_dotenv
from ollama import chat

import httpx

load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
MODEL_NAME = os.getenv("OLLAMA_MODEL")


def generate_ollama_completion(messages):
    response = chat(
        model=MODEL_NAME,
        messages=messages,
        options={"temperature": 0.2},
    )

    return response.message.content


def generate_hosted_completion(messages):
    url = os.getenv("HOSTED_LLM_URL")
    model = os.getenv("HOSTED_LLM_MODEL")
    api_key = os.getenv("HOSTED_LLM_API_KEY")

    if not url or not model or not api_key:
        raise ValueError("Hosted LLM configuration is incomplete")

    response = httpx.post(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
        },
        json={
            "model": model,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 256,
        },
        timeout=30.0,
    )

    response.raise_for_status()

    try:
        content = response.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise ValueError("Invalid hosted LLM response") from exc

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Hosted LLM returned empty or invalid content")

    return content


def generate_completion(messages):
    if LLM_PROVIDER == "ollama":
        return generate_ollama_completion(messages)

    if LLM_PROVIDER == "hosted":
        return generate_hosted_completion(messages)

    raise ValueError(f"Unsupported LLM provider: {LLM_PROVIDER}")
