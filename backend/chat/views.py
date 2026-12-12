from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser

from .serializers import (
    ChatUploadSerializer,
    SendMessageSerializer,
)

from response_generator import generate_persona_response

from vector_memory import (
    save_embedding,
    delete_persona_memories,
)

from .models import Persona, ChatImport, ChatMessage
from .quotas import reserve_daily_chat_quota
from pathlib import Path

import logging

from django.utils import timezone
from django.db import OperationalError, transaction
from django.db.models import Count, F
from django.shortcuts import get_object_or_404

from chat_parser import parse_chat_text
from personality_analyzer import analyze_participant

from collections import defaultdict

logger = logging.getLogger(__name__)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def chat_history(request):
    # get persona id from request
    persona_id = request.query_params.get("persona_id")

    # if not persona id then error
    if not persona_id:
        return Response(
            {"error": "Persona id is required"}, status=status.HTTP_400_BAD_REQUEST
        )

    # check persona id is valid
    try:
        persona_id = int(persona_id)
        if persona_id <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return Response(
            {"error": "Invalid persona id"}, status=status.HTTP_400_BAD_REQUEST
        )

    # get persona by Persona persona_id and user
    persona = get_object_or_404(Persona, id=persona_id, chat_import__user=request.user)

    # filter messages in ChatMessage
    messages = ChatMessage.objects.filter(persona=persona).order_by("id")

    # extract data(id, role, content) from messages
    data = [
        {"id": message.id, "role": message.role, "content": message.content}
        for message in messages
    ]

    # return persona_id, participant_name and messages
    return Response(
        {
            "persona_id": persona.id,
            "participant_name": persona.participant_name,
            "messages": data,
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_personas(request):
    personas = Persona.objects.filter(chat_import__user=request.user).order_by(
        "-created_at"
    )

    data = [
        {
            "id": persona.id,
            "participant_name": persona.participant_name,
            "chat_import_id": persona.chat_import_id,
        }
        for persona in personas
    ]

    return Response({"personas": data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser])
def upload_chat(request):
    serializer = ChatUploadSerializer(data=request.data)

    serializer.is_valid(raise_exception=True)

    uploaded_file = serializer.validated_data["file"]
    content = serializer.validated_data["content"]
    messages = parse_chat_text(content)

    if not messages:
        return Response(
            {"error": "No valid whatsapp messages found!"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # retrieveing messages by each sender i.e.
    # {"Rahul":[{"sender": "Rahul", "message": "Hey"}, {"sender": "Rahul", "message": "Hello"}],
    # "Ayush":[{"sender":"Ayush", "message":"How are you?"}, {"sender":"Ayush", "message": "I am fine."}]}
    messages_by_sender = defaultdict(list)  # initializing default dictionary

    for message in messages:
        messages_by_sender[message["sender"]].append(message)

    profiles = {
        participant: analyze_participant(participant_messages)
        for participant, participant_messages in sorted(messages_by_sender.items())
    }

    with transaction.atomic():
        chat_import = ChatImport.objects.create(
            user=request.user,
            original_filename=Path(uploaded_file.name).name,
            consent_confirmed=serializer.validated_data["consent"],
            consent_confirmed_at=timezone.now(),
        )

        personas = [
            Persona.objects.create(
                chat_import=chat_import,
                participant_name=participant,
                personality_data=profile,
            )
            for participant, profile in profiles.items()
        ]

    return Response(
        {
            "id": chat_import.id,
            "filename": chat_import.original_filename,
            "message_count": len(messages),
            "personas": [
                {"id": persona.id, "participant_name": persona.participant_name}
                for persona in personas
            ],
        },
        status=status.HTTP_201_CREATED,
    )


upload_chat.cls.throttle_scope = "upload"


def save_message_embedding(message_id, content, persona_id):
    try:
        save_embedding(message_id=message_id, message=content, persona_id=persona_id)
    except Exception:
        logger.exception("Failed to save embedding for message %s", message_id)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def chat_view(request):
    serializer = SendMessageSerializer(data=request.data)

    serializer.is_valid(raise_exception=True)

    persona_id = serializer.validated_data["persona_id"]
    user_message = serializer.validated_data["message"]

    # checking ownership of persona to the current user
    persona = get_object_or_404(Persona, id=persona_id, chat_import__user=request.user)
    expected_version = persona.conversation_version

    try:
        reserve_daily_chat_quota(request.user.pk)
    except OperationalError:
        logger.exception("Failed to reserve daily chat quota")
        return Response(
            {"error": "Unable to reserve chat quota. Please try again."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    persona_profile = persona.personality_data

    # loading history of this persona profile
    previous_messages = ChatMessage.objects.filter(persona=persona).order_by(
        "-created_at", "-id"
    )[:20]

    history = [
        {"role": message.role, "content": message.content}
        for message in reversed(previous_messages)
    ]

    # generate AI response
    try:
        reply = generate_persona_response(
            user_message=user_message,
            personality_profile=persona_profile,
            history=history,
            persona_id=persona.id,
        )
    except Exception:
        logger.exception("Failed to generate AI response")
        return Response(
            {"error": "Unable to generate response"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    with transaction.atomic():
        updated = Persona.objects.filter(
            id=persona.id,
            chat_import__user=request.user,
            conversation_version=expected_version,
        ).update(conversation_version=F("conversation_version") + 1)

        if updated == 0:
            return Response(
                {
                    "error": (
                        "The conversation has changed. " "Please refresh and try again."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        saved_user_message = ChatMessage.objects.create(
            persona=persona, role="user", content=user_message
        )

        ChatMessage.objects.create(persona=persona, role="assistant", content=reply)

    transaction.on_commit(
        lambda: save_message_embedding(
            saved_user_message.id, saved_user_message.content, persona.id
        )
    )

    return Response({"persona_id": persona.id, "reply": reply})


chat_view.cls.throttle_scope = "chat"


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def delete_persona(request, persona_id):
    persona = get_object_or_404(Persona, id=persona_id, chat_import__user=request.user)
    try:
        delete_persona_memories(persona_id)
    except Exception:
        logger.exception("Failed to delete memories for persona %s", persona.id)
        return Response(
            {"error": "Unable to delete persona memories, please try again."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    persona.delete()

    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_imports(request):
    imports = (
        ChatImport.objects.filter(user=request.user)
        .annotate(persona_count=Count("personas"))
        .order_by("-uploaded_at")
    )
    data = [
        {
            "id": chat_import.id,
            "original_filename": chat_import.original_filename,
            "uploaded_at": chat_import.uploaded_at,
            "persona_count": chat_import.persona_count,
        }
        for chat_import in imports
    ]
    return Response({"imports": data})


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def delete_import(request, import_id):
    chat_import = get_object_or_404(ChatImport, id=import_id, user=request.user)

    persona_ids = list(chat_import.personas.values_list("id", flat=True))

    try:
        for persona_id in persona_ids:
            delete_persona_memories(persona_id)
    except Exception:
        logger.exception("Failed to delete memories for import %s", import_id)

        return Response(
            {"error": "Unable to delete import memories. Please try again."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    chat_import.delete()

    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def clear_persona_history(request, persona_id):

    persona = get_object_or_404(Persona, id=persona_id, chat_import__user=request.user)

    try:
        with transaction.atomic():

            updated = Persona.objects.filter(id=persona.id).update(
                conversation_version=F("conversation_version") + 1
            )

            if updated == 0:
                return Response(
                    {"error": "Persona no longer exists."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            delete_persona_memories(persona.id)

            persona.messages.all().delete()

    except Exception:
        logger.exception("Failed to clear history for persona %s", persona.id)

        return Response(
            {"error": "Unable to clear persona memories."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return Response(status=status.HTTP_204_NO_CONTENT)
