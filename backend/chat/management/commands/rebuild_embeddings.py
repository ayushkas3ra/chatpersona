from django.core.management.base import BaseCommand, CommandError

from chat.models import ChatMessage
from vector_memory import save_embedding


class Command(BaseCommand):
    help = "Rebuild semantic memory embeddings from user messages"

    def handle(self, *args, **options):
        messages = ChatMessage.objects.filter(
            role="user"
        ).order_by("id")

        total = messages.count()
        processed = 0

        self.stdout.write(
            f"Found {total} user messages."
        )

        for message in messages.iterator(chunk_size=100):
            try:
                save_embedding(
                    message_id=message.id,
                    message=message.content,
                    persona_id=message.persona_id,
                )
            except Exception:
                raise CommandError(
                    f"Rebuild failed at message {message.id}. "
                    f"Processed {processed} messages."
                ) from None

            processed += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully rebuilt {processed} embeddings."
            )
        )