from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APITestCase
from rest_framework import status

from .models import ChatImport, Persona

User = get_user_model()


class UploadConsentTests(APITestCase):

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="testuser", password="TestPassword123!"
        )

        self.client.force_authenticate(user=self.user)

        self.url = reverse("upload-chat")

    def create_chat_file(self):
        content = (
            "[20/11/2026, 10:30] Alex: Hello!\n"
            "[20/11/2026, 10:31] Sam: Hey!\n"
            "[20/11/2026, 10:32] Alex: How are you?\n"
        )

        return SimpleUploadedFile(
            "sample.txt", content.encode("utf-8"), content_type="text/plain"
        )

    def test_missing_consent(self):
        response = self.client.post(
            self.url, {"file": self.create_chat_file()}, format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertIn("consent", response.data)

        self.assertEqual(ChatImport.objects.count(), 0)
        self.assertEqual(Persona.objects.count(), 0)

    def test_false_consent(self):
        response = self.client.post(
            self.url,
            {"file": self.create_chat_file(), "consent": "false"},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertIn("consent", response.data)

        self.assertEqual(ChatImport.objects.count(), 0)
        self.assertEqual(Persona.objects.count(), 0)

    def test_invalid_consent(self):
        response = self.client.post(
            self.url,
            {"file": self.create_chat_file(), "consent": "invalid"},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertIn("consent", response.data)

        self.assertEqual(ChatImport.objects.count(), 0)
        self.assertEqual(Persona.objects.count(), 0)

    def test_valid_consent(self):
        response = self.client.post(
            self.url,
            {"file": self.create_chat_file(), "consent": "true"},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.assertEqual(ChatImport.objects.count(), 1)
        self.assertEqual(Persona.objects.count(), 2)

        chat_import = ChatImport.objects.get()

        self.assertTrue(chat_import.consent_confirmed)

        self.assertEqual(chat_import.user, self.user)

    def test_consent_timestamp(self):
        before_upload = timezone.now()

        response = self.client.post(
            self.url,
            {"file": self.create_chat_file(), "consent": "true"},
            format="multipart",
        )

        after_upload = timezone.now()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        chat_import = ChatImport.objects.get()

        self.assertIsNotNone(chat_import.consent_confirmed_at)

        self.assertGreaterEqual(chat_import.consent_confirmed_at, before_upload)

        self.assertLessEqual(chat_import.consent_confirmed_at, after_upload)
