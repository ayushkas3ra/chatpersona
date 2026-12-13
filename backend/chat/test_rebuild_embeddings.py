from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from chat.models import ChatImport, Persona, ChatMessage


class RebuildEmbeddingsTests(TestCase):

    def setUp(self):
        user = get_user_model().objects.create_user(username="rebuilduser")

        chat_import = ChatImport.objects.create(
            user=user,
            original_filename="sample.txt",
            consent_confirmed=True,
        )

        self.persona = Persona.objects.create(
            chat_import=chat_import,
            participant_name="Alex",
        )

        self.message = ChatMessage.objects.create(
            persona=self.persona,
            role="user",
            content="I enjoy programming",
        )

        ChatMessage.objects.create(
            persona=self.persona,
            role="assistant",
            content="That sounds interesting",
        )

    @patch("chat.management.commands.rebuild_embeddings.save_embedding")
    def test_rebuild_only_user_messages(self, mock_save):
        output = StringIO()

        call_command(
            "rebuild_embeddings",
            stdout=output,
        )

        mock_save.assert_called_once_with(
            message_id=self.message.id,
            message=self.message.content,
            persona_id=self.persona.id,
        )

        self.assertIn(
            "Successfully rebuilt 1 embeddings.",
            output.getvalue(),
        )

    @patch("chat.management.commands.rebuild_embeddings.save_embedding")
    def test_rebuild_reports_failure(self, mock_save):
        mock_save.side_effect = RuntimeError("Embedding failed")

        with self.assertRaises(CommandError):
            call_command(
                "rebuild_embeddings",
                stdout=StringIO(),
            )
