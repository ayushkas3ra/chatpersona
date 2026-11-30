from unittest.mock import patch

from rest_framework import status
from rest_framework.test import APITestCase

from django.contrib.auth import get_user_model
from django.urls import reverse

from .models import ChatImport, Persona, ChatMessage

User = get_user_model()


class PersonaDeletionTests(APITestCase):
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

        self.persona = Persona.objects.create(
            chat_import=self.chat_import, participant_name="Ram"
        )

        self.second_persona = Persona.objects.create(
            chat_import=self.chat_import, participant_name="Shyam"
        )

        self.other_persona = Persona.objects.create(
            chat_import=self.other_import, participant_name="Ghanshyam"
        )

        self.message = ChatMessage.objects.create(
            persona=self.persona, role="user", content="hello"
        )

        self.url = reverse("delete-persona", kwargs={"persona_id": self.persona.id})

        self.client.force_authenticate(user=self.user)

    @patch("chat.views.delete_persona_memories")
    def test_delete_own_persona(self, mock_delete):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(Persona.objects.filter(id=self.persona.id).exists())

        mock_delete.assert_called_once_with(self.persona.id)

    @patch("chat.views.delete_persona_memories")
    def test_delete_associated_messages(self, mock_delete):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(ChatMessage.objects.filter(id=self.message.id).exists())

    @patch("chat.views.delete_persona_memories")
    def test_other_personas_unaffected(self, mock_delete):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertTrue(Persona.objects.filter(id=self.second_persona.id).exists())

        self.assertTrue(Persona.objects.filter(id=self.other_persona.id).exists())

        self.assertTrue(ChatImport.objects.filter(id=self.chat_import.id).exists())

        mock_delete.assert_called_once_with(self.persona.id)

    @patch("chat.views.delete_persona_memories")
    def test_cannot_delete_other_users_persona(self, mock_delete):
        url = reverse("delete-persona", kwargs={"persona_id": self.other_persona.id})

        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.assertTrue(Persona.objects.filter(id=self.other_persona.id).exists())

        mock_delete.assert_not_called()

    @patch("chat.views.delete_persona_memories")
    def test_unauthenticated_deletion(self, mock_delete):
        self.client.force_authenticate(user=None)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.assertTrue(Persona.objects.filter(id=self.persona.id).exists())

        mock_delete.assert_not_called()

    @patch("chat.views.delete_persona_memories")
    def test_nonexistent_persona(self, mock_delete):
        url = reverse("delete-persona", kwargs={"persona_id": 999999})

        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        mock_delete.assert_not_called()

    @patch("chat.views.delete_persona_memories")
    def test_vector_deletion_failure(self, mock_delete):
        mock_delete.side_effect = RuntimeError("ChromaDB unavailable")

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

        self.assertTrue(Persona.objects.filter(id=self.persona.id).exists())

        self.assertTrue(ChatMessage.objects.filter(id=self.message.id).exists())

        mock_delete.assert_called_once_with(self.persona.id)
