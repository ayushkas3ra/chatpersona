# import os

# from dotenv import load_dotenv
# from ollama import chat

# load_dotenv()

# MODEL_NAME = os.getenv("OLLAMA_MODEL")


# def generate_completion(messages):
#     response = chat(model=MODEL_NAME, messages=messages, options={"temperature": 0.2})
#     return response.message.content

import os

from dotenv import load_dotenv
from ollama import chat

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


def generate_completion(messages):
    if LLM_PROVIDER == "ollama":
        return generate_ollama_completion(messages)

    raise ValueError(f"Unsupported LLM provider: {LLM_PROVIDER}")
