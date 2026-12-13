import chromadb

from uuid import uuid4
from unittest.mock import patch

from django.test import TestCase
from django.contrib.auth import get_user_model

from chat.models import ChatImport, Persona, ChatMessage

from vector_memory import (
    save_embedding,
    search_semantic_memory,
    delete_persona_memories,
)

User = get_user_model()


class VectorMemoryIntegrationTest(TestCase):

    def setUp(self):
        self.client = chromadb.EphemeralClient()

        client_patcher = patch("vector_memory.client", self.client)

        client_patcher.start()
        self.addCleanup(client_patcher.stop)

        self.collection = self.client.create_collection(
            name=f"test_memories_{uuid4().hex}"
        )

        self.addCleanup(self.client.delete_collection, name=self.collection.name)

        self.user = User.objects.create_user(username="testuser")

        self.chat_import = ChatImport.objects.create(
            user=self.user, original_filename="sample.txt", consent_confirmed=True
        )

        self.persona1 = Persona.objects.create(
            chat_import=self.chat_import, participant_name="Alex"
        )

        self.persona2 = Persona.objects.create(
            chat_import=self.chat_import, participant_name="Sam"
        )

        self.message1 = ChatMessage.objects.create(
            persona=self.persona1, role="user", content="I love cricket"
        )

        self.message2 = ChatMessage.objects.create(
            persona=self.persona2, role="user", content="I love football"
        )

    def save_test_memories(self):
        save_embedding(
            message_id=self.message1.id,
            message=self.message1.content,
            persona_id=self.persona1.id,
        )

        save_embedding(
            message_id=self.message2.id,
            message=self.message2.content,
            persona_id=self.persona2.id,
        )

    def test_persona_memory_isolation(self):
        with patch("vector_memory.collection", self.collection):
            with patch("vector_memory.get_embedding", return_value=[0.1, 0.2, 0.3]):
                self.save_test_memories()

                results = search_semantic_memory(
                    question="Favorite sport?", persona_id=self.persona1.id, n_results=3
                )

                self.assertIn("I love cricket", results)
                self.assertNotIn("I love football", results)

    def test_delete_persona_memory(self):
        with patch("vector_memory.collection", self.collection):
            with patch("vector_memory.get_embedding", return_value=[0.1, 0.2, 0.3]):
                self.save_test_memories()

                delete_persona_memories(persona_id=self.persona1.id)

                self.assertEqual(self.collection.count(), 1)

                results = search_semantic_memory(
                    question="Favorite sport?", persona_id=self.persona2.id, n_results=3
                )

                self.assertEqual(results, ["I love football"])

                deleted_memories = self.collection.get(
                    where={"persona_id": self.persona1.id}
                )

                self.assertEqual(deleted_memories["ids"], [])

    def test_orphaned_embedding_ignored(self):
        with patch("vector_memory.collection", self.collection):
            with patch("vector_memory.get_embedding", return_value=[0.1, 0.2, 0.3]):
                self.save_test_memories()

                self.message1.delete()

                self.assertEqual(self.collection.count(), 2)

                results = search_semantic_memory(
                    question="Favorite sport?", persona_id=self.persona1.id
                )

                self.assertEqual(results, [])

    def test_returns_sql_content(self):
        with patch("vector_memory.collection", self.collection):
            with patch("vector_memory.get_embedding", return_value=[0.1, 0.2, 0.3]):
                self.save_test_memories()

                self.message1.content = "Updated SQL content"

                self.message1.save(update_fields=["content"])

                results = search_semantic_memory(
                    question="Favorite sport?", persona_id=self.persona1.id
                )

                self.assertEqual(results, ["Updated SQL content"])

    def test_incorrect_persona_association_rejected(self):
        with patch("vector_memory.collection", self.collection):
            with patch("vector_memory.get_embedding", return_value=[0.1, 0.2, 0.3]):
                save_embedding(
                    message_id=self.message2.id,
                    message=self.message2.content,
                    persona_id=self.persona1.id,
                )

                results = search_semantic_memory(
                    question="Favorite sport?", persona_id=self.persona1.id
                )

                self.assertEqual(results, [])
