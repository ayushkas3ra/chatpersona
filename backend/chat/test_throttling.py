from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework.throttling import SimpleRateThrottle

from chat.models import ChatImport, ChatMessage, Persona

User = get_user_model()


class EndpointThrottleTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.addCleanup(cache.clear)

    def create_chat_file(self):
        content = (
            "[20/11/2026, 10:30] Alex: Hello!\n"
            "[20/11/2026, 10:31] Sam: Hey!\n"
            "[20/11/2026, 10:32] Alex: How are you?\n"
        )
        return SimpleUploadedFile(
            "sample.txt", content.encode("utf-8"), content_type="text/plain"
        )

    def create_persona(self, user, participant_name="Alex"):
        chat_import = ChatImport.objects.create(
            user=user, original_filename="sample.txt", consent_confirmed=True
        )
        return Persona.objects.create(
            chat_import=chat_import,
            participant_name=participant_name,
            personality_data={},
        )

    def post_chat(self, client, persona, remote_addr=None):
        extra = {"REMOTE_ADDR": remote_addr} if remote_addr else {}
        return client.post(
            "/api/chat/",
            {"persona_id": persona.id, "message": "Hello!"},
            format="json",
            **extra,
        )

    def post_upload(self, client, remote_addr=None):
        extra = {"REMOTE_ADDR": remote_addr} if remote_addr else {}
        return client.post(
            "/api/uploads/",
            {"file": self.create_chat_file(), "consent": "true"},
            format="multipart",
            **extra,
        )

    def assert_throttled(self, response):
        self.assertEqual(response.status_code, 429)
        self.assertIn("Retry-After", response)

    def test_registration_is_ip_scoped_and_ignores_forwarded_ips(self):
        existing_user = User.objects.create_user(username="existing")

        for request_number in range(1):
            response = self.client.post(
                "/api/auth/register/",
                {
                    "username": f"registered{request_number}",
                    "password": "StrongTestPassword123!",
                },
                format="json",
                REMOTE_ADDR="192.0.2.10",
                HTTP_X_FORWARDED_FOR=f"198.51.100.{request_number + 1}",
            )
            self.assertEqual(response.status_code, 201)

        self.client.force_login(existing_user)
        response = self.client.post(
            "/api/auth/register/",
            {"username": "blocked", "password": "StrongTestPassword123!"},
            format="json",
            REMOTE_ADDR="192.0.2.10",
            HTTP_X_FORWARDED_FOR="203.0.113.1",
        )
        self.assert_throttled(response)

        response = self.client.post(
            "/api/auth/register/",
            {"username": "other-ip", "password": "StrongTestPassword123!"},
            format="json",
            REMOTE_ADDR="192.0.2.11",
            HTTP_X_FORWARDED_FOR="203.0.113.1",
        )
        self.assertEqual(response.status_code, 201)

    def test_login_limit_uses_ip_after_authentication_and_has_separate_scope(self):
        User.objects.create_user(
            username="login-user", password="StrongTestPassword123!"
        )

        for _ in range(10):
            response = self.client.post(
                "/api/auth/login/",
                {"username": "login-user", "password": "StrongTestPassword123!"},
                format="json",
                REMOTE_ADDR="192.0.2.20",
            )
            self.assertEqual(response.status_code, 200)

        response = self.client.post(
            "/api/auth/login/",
            {"username": "login-user", "password": "StrongTestPassword123!"},
            format="json",
            REMOTE_ADDR="192.0.2.20",
        )
        self.assert_throttled(response)

        response = self.client.post(
            "/api/auth/login/",
            {"username": "login-user", "password": "StrongTestPassword123!"},
            format="json",
            REMOTE_ADDR="192.0.2.21",
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            "/api/auth/register/",
            {
                "username": "login-scope-independent",
                "password": "StrongTestPassword123!",
            },
            format="json",
            REMOTE_ADDR="192.0.2.20",
        )
        self.assertEqual(response.status_code, 201)

    def test_chat_limit_does_not_call_inference_after_throttling(self):
        user = User.objects.create_user(username="chat-user")
        self.client.force_login(user)
        persona = self.create_persona(user)

        with patch(
            "chat.views.generate_persona_response", return_value="Hi!"
        ) as generate:
            for _ in range(10):
                response = self.post_chat(
                    self.client, persona, remote_addr="192.0.2.30"
                )
                self.assertEqual(response.status_code, 200)

            response = self.post_chat(self.client, persona)

        self.assert_throttled(response)
        self.assertEqual(generate.call_count, 10)
        self.assertEqual(ChatMessage.objects.filter(persona=persona).count(), 20)

        response = self.post_upload(self.client)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(ChatImport.objects.filter(user=user).count(), 2)

    def test_chat_counters_are_independent_for_authenticated_users(self):
        first_user = User.objects.create_user(username="first-user")
        second_user = User.objects.create_user(username="second-user")
        first_persona = self.create_persona(first_user)
        second_persona = self.create_persona(second_user)
        first_client = APIClient()
        second_client = APIClient()
        first_client.force_login(first_user)
        second_client.force_login(second_user)

        with patch("chat.views.generate_persona_response", return_value="Hi!"):
            for _ in range(10):
                self.assertEqual(
                    self.post_chat(first_client, first_persona).status_code,
                    200,
                )

            self.assert_throttled(self.post_chat(first_client, first_persona))
            self.assertEqual(
                self.post_chat(second_client, second_persona).status_code,
                200,
            )

    def test_upload_limit_rejects_without_creating_records_and_is_user_scoped(self):
        first_user = User.objects.create_user(username="upload-user")
        second_user = User.objects.create_user(username="other-upload-user")
        first_client = APIClient()
        second_client = APIClient()
        first_client.force_login(first_user)
        second_client.force_login(second_user)

        for _ in range(5):
            response = self.post_upload(first_client)
            self.assertEqual(response.status_code, 201)

        self.assert_throttled(self.post_upload(first_client, remote_addr="192.0.2.40"))
        self.assertEqual(ChatImport.objects.count(), 5)

        response = self.post_upload(second_client)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(ChatImport.objects.count(), 6)

        persona = self.create_persona(first_user)
        with patch("chat.views.generate_persona_response", return_value="Hi!"):
            response = self.post_chat(first_client, persona)
        self.assertEqual(response.status_code, 200)

    def test_unscoped_endpoints_are_unaffected(self):
        for _ in range(12):
            response = self.client.get("/api/auth/csrf/")
            self.assertEqual(response.status_code, 200)

    def test_requests_are_allowed_after_the_throttle_window(self):
        current_time = [1_000.0]
        with patch.object(
            SimpleRateThrottle, "timer", side_effect=lambda: current_time[0]
        ):
            for request_number in range(1):
                response = self.client.post(
                    "/api/auth/register/",
                    {
                        "username": f"timed{request_number}",
                        "password": "StrongTestPassword123!",
                    },
                    format="json",
                )
                self.assertEqual(response.status_code, 201)

            self.assert_throttled(
                self.client.post(
                    "/api/auth/register/",
                    {"username": "timed-blocked", "password": "StrongTestPassword123!"},
                    format="json",
                )
            )

            current_time[0] += 3601
            response = self.client.post(
                "/api/auth/register/",
                {"username": "timed-again", "password": "StrongTestPassword123!"},
                format="json",
            )
            self.assertEqual(response.status_code, 201)
