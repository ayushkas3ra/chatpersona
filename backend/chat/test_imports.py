from unittest.mock import patch, call

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APITestCase
from rest_framework import status

from .models import ChatImport, Persona, ChatMessage

User = get_user_model()


class ImportTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", password="StrongTestPassword123!"
        )

        self.otheruser = User.objects.create_user(
            username="otheruser", password="StrongTestPassword123!"
        )

        self.chat_import = ChatImport.objects.create(
            user=self.user, original_filename="sample.txt"
        )

        self.other_import = ChatImport.objects.create(
            user=self.otheruser, original_filename="private.txt"
        )

        self.persona1 = Persona.objects.create(
            chat_import=self.chat_import, participant_name="Ram"
        )

        self.persona2 = Persona.objects.create(
            chat_import=self.chat_import, participant_name="Shyam"
        )

        self.otherpersona = Persona.objects.create(
            chat_import=self.other_import, participant_name="Ghanshyam"
        )

        self.message = ChatMessage.objects.create(
            persona=self.persona1, role="user", content="Hello!"
        )

        self.list_url = reverse("list-imports")

        self.delete_url = reverse(
            "delete-import", kwargs={"import_id": self.chat_import.id}
        )

        self.client.force_authenticate(user=self.user)

    def test_list_own_imports(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        imports = response.data["imports"]

        self.assertEqual(len(imports), 1)

        self.assertEqual(imports[0]["id"], self.chat_import.id)

    def test_import_persona_count(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(response.data["imports"][0]["persona_count"], 2)

    def test_unauthenticated_import_listing(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @patch("chat.views.delete_persona_memories")
    def test_delete_import(self, mock_delete):
        response = self.client.delete(self.delete_url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(ChatImport.objects.filter(id=self.chat_import.id).exists())

        mock_delete.assert_has_calls(
            [call(self.persona1.id), call(self.persona2.id)], any_order=True
        )

        self.assertEqual(mock_delete.call_count, 2)

    @patch("chat.views.delete_persona_memories")
    def test_cascade_deletion(self, mock_delete):
        response = self.client.delete(self.delete_url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(
            Persona.objects.filter(id__in=[self.persona1.id, self.persona2.id]).exists()
        )

        self.assertFalse(ChatMessage.objects.filter(id=self.message.id).exists())

    @patch("chat.views.delete_persona_memories")
    def test_unrelated_import_unaffected(self, mock_delete):
        response = self.client.delete(self.delete_url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertTrue(ChatImport.objects.filter(id=self.other_import.id).exists())

        self.assertTrue(Persona.objects.filter(id=self.otherpersona.id).exists())

    @patch("chat.views.delete_persona_memories")
    def test_unauthenticated_deletion(self, mock_delete):
        self.client.force_authenticate(user=None)

        response = self.client.delete(self.delete_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.assertTrue(ChatImport.objects.filter(id=self.chat_import.id).exists())

        mock_delete.assert_not_called()

    @patch("chat.views.delete_persona_memories")
    def test_nonexistent_import(self, mock_delete):
        url = reverse("delete-import", kwargs={"import_id": 999999})

        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        mock_delete.assert_not_called()

    @patch("chat.views.delete_persona_memories")
    def test_partial_vector_failure(self, mock_delete):
        mock_delete.side_effect = [None, RuntimeError("ChromaDB unavailable")]

        response = self.client.delete(self.delete_url)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

        self.assertTrue(ChatImport.objects.filter(id=self.chat_import.id).exists())

        self.assertEqual(
            Persona.objects.filter(chat_import=self.chat_import).count(), 2
        )

        self.assertTrue(ChatMessage.objects.filter(id=self.message.id).exists())

        self.assertEqual(mock_delete.call_count, 2)

    @patch("chat.views.delete_persona_memories")
    def test_cannot_delete_other_import(self, mock_delete):
        url = reverse("delete-import", kwargs={"import_id": self.other_import.id})

        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.assertTrue(ChatImport.objects.filter(id=self.other_import.id).exists())

        mock_delete.assert_not_called()
