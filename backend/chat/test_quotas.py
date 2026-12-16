import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta, timezone as fixed_timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient, APITransactionTestCase

from .models import (
    ApplicationDailyChatUsage,
    ChatImport,
    ChatMessage,
    Persona,
    UserDailyChatUsage,
)


class DailyChatQuotaTests(APITransactionTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user, self.persona, self.client = self.create_chat("first-user")
        self.clock = self.enterContext(
            patch(
                "chat.quotas.timezone.now",
                return_value=datetime(2026, 12, 11, 12, tzinfo=UTC),
            )
        )
        self.day = self.clock.return_value.date()
        self.retrieve = self.enterContext(
            patch("response_generator.search_semantic_memory", return_value=[])
        )
        self.generate = self.enterContext(
            patch("response_generator.generate_completion", return_value="Hi!")
        )
        self.enterContext(patch("chat.views.save_embedding"))

    def create_chat(self, username):
        user = get_user_model().objects.create_user(username=username)
        chat_import = ChatImport.objects.create(
            user=user, original_filename="sample.txt"
        )
        persona = Persona.objects.create(
            chat_import=chat_import, participant_name="Alex"
        )
        client = APIClient()
        client.force_authenticate(user=user)
        return user, persona, client

    def post_chat(self, client=None, persona=None, message="Hello!"):
        return (client or self.client).post(
            reverse("chat"),
            {"persona_id": (persona or self.persona).pk, "message": message},
            format="json",
        )

    def assert_quota_exhausted(self, response, wait="43200"):
        self.assertEqual(response.status_code, 429)
        self.assertIn("Daily chat quota exceeded", response.data["detail"])
        self.assertEqual(response["Retry-After"], wait)

    def assert_usage(self, user_count, app_count, *, user=None, day=None):
        day = day or self.day
        self.assertEqual(
            UserDailyChatUsage.objects.get(
                user=user or self.user, day=day
            ).request_count,
            user_count,
        )
        self.assertEqual(
            ApplicationDailyChatUsage.objects.get(day=day).request_count, app_count
        )

    def assert_no_chat_work(self):
        self.retrieve.assert_not_called()
        self.generate.assert_not_called()
        self.assertFalse(ChatMessage.objects.exists())

    @override_settings(CHAT_DAILY_USER_LIMIT=20, CHAT_DAILY_APP_LIMIT=100)
    def test_user_limit_applies_across_personas(self):
        second_persona = Persona.objects.create(
            chat_import=self.persona.chat_import, participant_name="Sam"
        )
        UserDailyChatUsage.objects.create(
            user=self.user, day=self.day, request_count=19
        )
        ApplicationDailyChatUsage.objects.create(day=self.day, request_count=19)

        self.assertEqual(self.post_chat().status_code, 200)
        self.assert_quota_exhausted(self.post_chat(persona=second_persona))

        self.assert_usage(20, 20)
        self.retrieve.assert_called_once()
        self.generate.assert_called_once()
        self.assertEqual(ChatMessage.objects.count(), 2)

    @override_settings(CHAT_DAILY_USER_LIMIT=20, CHAT_DAILY_APP_LIMIT=100)
    def test_application_limit_rolls_back_existing_and_new_user_reservations(self):
        other_user, other_persona, other_client = self.create_chat("second-user")
        ApplicationDailyChatUsage.objects.create(day=self.day, request_count=99)

        self.assertEqual(self.post_chat().status_code, 200)
        self.assert_quota_exhausted(self.post_chat())
        self.assert_quota_exhausted(self.post_chat(other_client, other_persona))

        self.assert_usage(1, 100)
        self.assertFalse(UserDailyChatUsage.objects.filter(user=other_user).exists())
        self.retrieve.assert_called_once()
        self.generate.assert_called_once()
        self.assertEqual(ChatMessage.objects.count(), 2)

    @override_settings(CHAT_DAILY_USER_LIMIT=1, CHAT_DAILY_APP_LIMIT=100)
    def test_users_have_independent_daily_counts(self):
        other_user, other_persona, other_client = self.create_chat("second-user")

        self.assertEqual(self.post_chat().status_code, 200)
        self.assert_quota_exhausted(self.post_chat())
        self.assertEqual(self.post_chat(other_client, other_persona).status_code, 200)

        self.assert_usage(1, 2)
        self.assert_usage(1, 2, user=other_user)

    @override_settings(CHAT_DAILY_USER_LIMIT=1, CHAT_DAILY_APP_LIMIT=1)
    def test_both_quotas_roll_over_at_utc_midnight(self):
        self.clock.return_value = datetime(2026, 12, 11, 23, 59, 58, 750000, tzinfo=UTC)
        with timezone.override(fixed_timezone(timedelta(hours=-8))):
            self.assertEqual(self.post_chat().status_code, 200)
            self.assert_quota_exhausted(self.post_chat(), wait="2")

            self.clock.return_value = datetime(2026, 12, 12, tzinfo=UTC)
            self.assertEqual(self.post_chat().status_code, 200)

        self.assert_usage(1, 1)
        self.assert_usage(1, 1, day=self.day + timedelta(days=1))

    @override_settings(CHAT_DAILY_USER_LIMIT=1, CHAT_DAILY_APP_LIMIT=100)
    def test_failed_inference_consumes_both_quotas(self):
        self.generate.side_effect = RuntimeError("Inference unavailable")
        with self.assertLogs("chat.views", level="ERROR"):
            response = self.post_chat()

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data, {"error": "Unable to generate response"})
        self.assert_quota_exhausted(self.post_chat())
        self.assert_usage(1, 1)
        self.retrieve.assert_called_once()
        self.generate.assert_called_once()
        self.assertFalse(ChatMessage.objects.exists())

    def test_invalid_unauthenticated_and_unowned_requests_use_no_quota(self):
        _, other_persona, _ = self.create_chat("second-user")

        self.assertEqual(self.post_chat(APIClient()).status_code, 403)
        self.assertEqual(self.post_chat(message="   ").status_code, 400)
        self.assertEqual(self.post_chat(persona=other_persona).status_code, 404)

        self.assertFalse(UserDailyChatUsage.objects.exists())
        self.assertFalse(ApplicationDailyChatUsage.objects.exists())
        self.assert_no_chat_work()

    @override_settings(CHAT_DAILY_USER_LIMIT=1, CHAT_DAILY_APP_LIMIT=1)
    def test_quota_survives_a_cache_reset(self):
        _, other_persona, other_client = self.create_chat("second-user")
        self.assertEqual(self.post_chat().status_code, 200)

        cache.clear()

        self.assert_quota_exhausted(self.post_chat())
        self.assert_quota_exhausted(self.post_chat(other_client, other_persona))
        self.assert_usage(1, 1)

    def test_sqlite_writer_lock_prevents_unreserved_inference(self):
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA busy_timeout")
            previous_timeout = cursor.fetchone()[0]
            cursor.execute("PRAGMA busy_timeout = 0")
            try:
                with closing(
                    sqlite3.connect(connection.settings_dict["NAME"], uri=True)
                ) as writer:
                    writer.execute("BEGIN IMMEDIATE")
                    with self.assertLogs("chat.views", level="ERROR"):
                        response = self.post_chat()
            finally:
                cursor.execute(f"PRAGMA busy_timeout = {previous_timeout}")

        self.assertEqual(response.status_code, 503)
        self.assertFalse(UserDailyChatUsage.objects.exists())
        self.assertFalse(ApplicationDailyChatUsage.objects.exists())
        self.assert_no_chat_work()
        self.assertEqual(self.post_chat().status_code, 200)
        self.assert_usage(1, 1)
