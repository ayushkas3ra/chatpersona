from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APITestCase
from rest_framework import status

from .models import ChatImport, Persona, ChatMessage

User = get_user_model()


class ClearHistoryTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", password="TestPassword123!"
        )

        self.other_user = User.objects.create_user(
            username="otheruser", password="TestPassword123!"
        )

        self.chat_import = ChatImport.objects.create(
            user=self.user, original_filename="sample.txt"
        )

        self.other_import = ChatImport.objects.create(
            user=self.other_user, original_filename="other.txt"
        )

        self.profile = {"total_messages": 10, "average_words_per_message": 4}

        self.persona = Persona.objects.create(
            chat_import=self.chat_import,
            participant_name="Rahul",
            personality_data=self.profile,
        )

        self.second_persona = Persona.objects.create(
            chat_import=self.chat_import, participant_name="Alex"
        )

        self.other_persona = Persona.objects.create(
            chat_import=self.other_import, participant_name="Sam"
        )

        ChatMessage.objects.create(persona=self.persona, role="user", content="Hello!")

        ChatMessage.objects.create(
            persona=self.persona, role="assistant", content="Hey!"
        )

        ChatMessage.objects.create(
            persona=self.second_persona, role="user", content="How are you?"
        )

        ChatMessage.objects.create(
            persona=self.other_persona, role="user", content="Good morning!"
        )

        self.url = reverse(
            "clear-persona-history", kwargs={"persona_id": self.persona.id}
        )

        self.client.force_authenticate(user=self.user)

    @patch("chat.views.delete_persona_memories")
    def test_clear_history(self, mock_delete):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertEqual(self.persona.messages.count(), 0)

        mock_delete.assert_called_once_with(self.persona.id)

    @patch("chat.views.delete_persona_memories")
    def test_preserve_persona(self, mock_delete):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.persona.refresh_from_db()

        self.assertEqual(self.persona.personality_data, self.profile)

        self.assertTrue(ChatImport.objects.filter(id=self.chat_import.id).exists())

    @patch("chat.views.delete_persona_memories")
    def test_other_personas_unaffected(self, mock_delete):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertEqual(self.second_persona.messages.count(), 1)

        self.assertEqual(self.other_persona.messages.count(), 1)

        mock_delete.assert_called_once_with(self.persona.id)

    @patch("chat.views.delete_persona_memories")
    def test_cannot_clear_other_users_history(self, mock_delete):
        url = reverse(
            "clear-persona-history", kwargs={"persona_id": self.other_persona.id}
        )

        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.assertEqual(self.other_persona.messages.count(), 1)

        mock_delete.assert_not_called()

    @patch("chat.views.delete_persona_memories")
    def test_unauthenticated_clear_history(self, mock_delete):
        self.client.force_authenticate(user=None)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.assertEqual(self.persona.messages.count(), 2)

        mock_delete.assert_not_called()

    @patch("chat.views.delete_persona_memories")
    def test_nonexistent_persona(self, mock_delete):
        url = reverse("clear-persona-history", kwargs={"persona_id": 999999})

        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        mock_delete.assert_not_called()

    @patch("chat.views.delete_persona_memories")
    def test_vector_deletion_failure(self, mock_delete):
        mock_delete.side_effect = RuntimeError("ChromaDB unavailable")

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

        self.assertEqual(self.persona.messages.count(), 2)

        mock_delete.assert_called_once_with(self.persona.id)
