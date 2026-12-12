import os

from dotenv import load_dotenv
from ollama import chat

load_dotenv()

MODEL_NAME = os.getenv("OLLAMA_MODEL")


def generate_completion(messages):
    response = chat(model=MODEL_NAME, messages=messages, options={"temperature": 0.2})
    return response.message.content
