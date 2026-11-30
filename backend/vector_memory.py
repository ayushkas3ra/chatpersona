import chromadb
import ollama
from pathlib import Path

# dynamic path
BASE_DIR = Path(__file__).resolve().parent.parent

Chroma_PATH = BASE_DIR / "data" / "chroma_db"

client = chromadb.PersistentClient(path=str(Chroma_PATH))

collection = client.get_or_create_collection(name="chatpersona_persona_memories")

EMBEDDING_MODEL = "nomic-embed-text"


def get_embedding(message, model=EMBEDDING_MODEL):
    response = ollama.embed(model=model, input=message)
    return response["embeddings"][0]

def save_embedding(message_id, message, persona_id):
    embedding = get_embedding(message)

    collection.upsert(
        ids=[f"persona:{persona_id}:message:{message_id}"],
        embeddings=[embedding],
        documents=[message],
        metadatas=[{"persona_id": int(persona_id)}],
    )


def search_semantic_memory(question, persona_id, n_results=3):
    question_embedding = get_embedding(question)

    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=n_results,
        where={"persona_id": persona_id},
        include=["documents"],
    )

    return results["documents"][0]


def delete_persona_memories(persona_id):
    collection.delete(where={"persona_id": int(persona_id)})
