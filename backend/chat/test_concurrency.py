from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from django.db.models import F

from rest_framework.test import APITestCase
from rest_framework import status

from unittest.mock import patch

from .models import Persona, ChatImport, ChatMessage

User = get_user_model()


class ConcurrencyTests(APITestCase):

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="testuser", password="TestPassword123!"
        )

        self.client.force_authenticate(user=self.user)

        self.chat_import = ChatImport.objects.create(
            user=self.user, original_filename="sample.txt", consent_confirmed=True
        )

        self.persona = Persona.objects.create(
            chat_import=self.chat_import, participant_name="Alex", personality_data={}
        )

        self.chat_url = reverse("chat")

        self.clear_url = reverse("clear-persona-history", args=[self.persona.id])

        self.payload = {"persona_id": self.persona.id, "message": "Hello!"}

    @patch("chat.views.generate_persona_response")
    def test_successful_chat_increments_version(self, mock_generate):
        mock_generate.return_value = "Hey!"

        response = self.client.post(self.chat_url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.persona.refresh_from_db()

        self.assertEqual(self.persona.conversation_version, 1)

        self.assertEqual(self.persona.messages.count(), 2)

    @patch("chat.views.generate_persona_response")
    def test_outdated_response_rejected(self, mock_generate):
        def simulate_concurrent_update(*args, **kwargs):
            Persona.objects.filter(id=self.persona.id).update(
                conversation_version=F("conversation_version") + 1
            )

            return "Hey!"

        mock_generate.side_effect = simulate_concurrent_update

        response = self.client.post(self.chat_url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

        self.persona.refresh_from_db()

        self.assertEqual(self.persona.conversation_version, 1)

        self.assertEqual(self.persona.messages.count(), 0)

    @patch("chat.views.generate_persona_response")
    def test_persona_deleted_during_generation(self, mock_generate):
        persona_id = self.persona.id

        def simulate_deletion(*args, **kwargs):
            Persona.objects.filter(id=persona_id).delete()

            return "Hey!"

        mock_generate.side_effect = simulate_deletion

        response = self.client.post(self.chat_url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

        self.assertFalse(Persona.objects.filter(id=persona_id).exists())

        self.assertEqual(ChatMessage.objects.count(), 0)

    @patch("chat.views.delete_persona_memories")
    def test_clear_history_increments_version(self, mock_delete):
        ChatMessage.objects.create(persona=self.persona, role="user", content="Hello!")

        response = self.client.delete(self.clear_url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.persona.refresh_from_db()

        self.assertEqual(self.persona.conversation_version, 1)

        self.assertEqual(self.persona.messages.count(), 0)

        mock_delete.assert_called_once_with(self.persona.id)

    @patch("chat.views.delete_persona_memories")
    def test_clear_failure_rolls_back_version(self, mock_delete):
        ChatMessage.objects.create(persona=self.persona, role="user", content="Hello!")

        mock_delete.side_effect = RuntimeError("ChromaDB unavailable")

        with self.assertLogs("chat.views", level="ERROR"):
            response = self.client.delete(self.clear_url)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

        self.persona.refresh_from_db()

        self.assertEqual(self.persona.conversation_version, 0)

        self.assertEqual(self.persona.messages.count(), 1)
