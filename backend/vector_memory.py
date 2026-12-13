# import chromadb
# import ollama
# from pathlib import Path

import os

import chromadb
from pathlib import Path
from functools import lru_cache
from fastembed import TextEmbedding

from chat.models import ChatMessage

# dynamic path
BASE_DIR = Path(__file__).resolve().parent.parent

# Chroma_PATH = BASE_DIR / "data" / "chroma_db"

Chroma_PATH = Path(
    os.getenv(
        "CHROMA_DB_PATH",
        str(BASE_DIR / "data" / "chroma_db"),
    )
)

client = chromadb.PersistentClient(path=str(Chroma_PATH))

# collection = client.get_or_create_collection(name="chatpersona_persona_memories")

LEGACY_COLLECTION_NAME = "chatpersona_persona_memories"

COLLECTION_NAME = "chatpersona_memories_minilm_l6_v2"

collection = client.get_or_create_collection(name=COLLECTION_NAME)

# EMBEDDING_MODEL = "nomic-embed-text"


# def get_embedding(message, model=EMBEDDING_MODEL):
#     response = ollama.embed(model=model, input=message)
#     return response["embeddings"][0]

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_embedding_model(model=EMBEDDING_MODEL):
    return TextEmbedding(model_name=model)


def get_embedding(message, model=EMBEDDING_MODEL):
    embedding_model = get_embedding_model(model)
    embedding = next(embedding_model.embed([message]))

    return embedding.tolist()


def save_embedding(message_id, message, persona_id):
    embedding = get_embedding(message)

    collection.upsert(
        ids=[f"persona:{persona_id}:message:{message_id}"],
        embeddings=[embedding],
        documents=[message],
        metadatas=[{"persona_id": int(persona_id)}],
    )


def extract_message_id(embedding_id, persona_id):
    prefix = f"persona:{persona_id}:message:"

    if not embedding_id.startswith(prefix):
        return None

    try:
        message_id = int(embedding_id[len(prefix) :])

        if message_id <= 0:
            return None

        return message_id

    except ValueError:
        return None


def search_semantic_memory(question, persona_id, n_results=3):
    question_embedding = get_embedding(question)

    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=n_results,
        where={"persona_id": int(persona_id)},
        include=[],
    )

    embedding_ids = results["ids"][0]

    message_ids = []

    for embedding_id in embedding_ids:
        message_id = extract_message_id(embedding_id, persona_id)

        if message_id is not None:
            message_ids.append(message_id)

    if not message_ids:
        return []

    messages = ChatMessage.objects.filter(
        id__in=message_ids, persona_id=persona_id, role="user"
    ).values_list("id", "content")

    message_map = dict(messages)

    return [
        message_map[message_id]
        for message_id in message_ids
        if message_id in message_map
    ]


# def delete_persona_memories(persona_id):
#     collection.delete(where={"persona_id": int(persona_id)})


# def delete_persona_memories(persona_id):
#     filters = {"persona_id": int(persona_id)}

#     collection.delete(where=filters)

#     collection_names = [item.name for item in client.list_collections()]

#     if LEGACY_COLLECTION_NAME in collection_names:
#         legacy_collection = client.get_collection(name=LEGACY_COLLECTION_NAME)

#         legacy_collection.delete(where=filters)


def delete_persona_memories(persona_id):
    filters = {"persona_id": int(persona_id)}

    collection.delete(where=filters)

    collection_names = [item.name for item in client.list_collections()]

    if LEGACY_COLLECTION_NAME in collection_names:
        legacy_collection = client.get_collection(name=LEGACY_COLLECTION_NAME)

        legacy_collection.delete(where=filters)
