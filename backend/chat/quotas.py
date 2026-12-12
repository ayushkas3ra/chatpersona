from datetime import UTC, datetime, time, timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import Throttled

from .models import ApplicationDailyChatUsage, UserDailyChatUsage


def _increment_usage(model, limit, **key):
    # Start with a write to avoid upgrading a SQLite read transaction.
    model.objects.bulk_create([model(**key)], ignore_conflicts=True)
    return model.objects.filter(**key, request_count__lt=limit).update(
        request_count=F("request_count") + 1
    )


def reserve_daily_chat_quota(user_id):
    # Commit the reservation before retrieval or inference starts.
    with transaction.atomic(durable=True):
        day = timezone.now().astimezone(UTC).date()
        user_reserved = _increment_usage(
            UserDailyChatUsage, settings.CHAT_DAILY_USER_LIMIT, user_id=user_id, day=day
        )
        if user_reserved and _increment_usage(
            ApplicationDailyChatUsage, settings.CHAT_DAILY_APP_LIMIT, day=day
        ):
            return

        reset_at = datetime.combine(day + timedelta(days=1), time.min, tzinfo=UTC)
        wait = max(1, (reset_at - timezone.now()).total_seconds())
        raise Throttled(wait=wait, detail="Daily chat quota exceeded.")
