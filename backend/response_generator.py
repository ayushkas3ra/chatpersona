import json
from ollama import chat

import os
from dotenv import load_dotenv

load_dotenv()


from vector_memory import search_semantic_memory

MODEL_NAME = os.getenv("OLLAMA_MODEL")


# new response generator
def generate_persona_response(user_message, personality_profile, history, persona_id):
    # check is message is empty
    if not user_message.strip():
        raise ValueError("Message can not be empty!")

        # retrieve relevent older memories
    try:
        relevent_memories = search_semantic_memory(
            question=user_message, persona_id=persona_id, n_results=3
        )
    except Exception:
        relevent_memories = []

    # dump style information
    style_information = json.dumps(personality_profile, indent=2, ensure_ascii=False)

    memory_information = json.dumps(relevent_memories, indent=2, ensure_ascii=False)

    # system prompt
    system_prompt = f"""
    You are ChatPersona, an AI communication-style simulator.

    Generate a fictional response using the communication
    style described below.

    COMMUNICATION PROFILE:
    {style_information}

    RELEVENT_PREVIOUS_MEMORIES:
    {memory_information}

    RULES:
    1. Use the vocabulary and writing style in the profile.
    2. Keep responses natural and conversational.
    3. Use emojis and punctuation appropriately.
    4. Consider previous conversation messages.
    5. Never invent memories or personal facts.
    6. Never claim to actually be the participant.
    7. If you don't know something, say so.

    Return only the suggested reply.
    """

    # message
    messages = [{"role": "system", "content": system_prompt}]

    # extend message
    messages.extend(history)

    # append user message in message
    messages.append({"role": "user", "content": user_message})

    # generate response
    response = chat(model=MODEL_NAME, messages=messages, options={"temperature": 0.2})

    # return respose content
    return response.message.content
