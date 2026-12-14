from django.urls import path
from .views import (
    chat_history,
    list_personas,
    upload_chat,
    chat_view,
    delete_persona,
    list_imports,
    delete_import,
    clear_persona_history,
)

urlpatterns = [
    path("chat/", chat_view, name="chat"),
    path("history/", chat_history, name="chat-history"),
    path("personas/", list_personas, name="list-personas"),
    path("personas/<int:persona_id>/", delete_persona, name="delete-persona"),
    path("uploads/", upload_chat, name="upload-chat"),
    path("imports/", list_imports, name="list-imports"),
    path("imports/<int:import_id>/", delete_import, name="delete-import"),
    path(
        "personas/<int:persona_id>/history/",
        clear_persona_history,
        name="clear-persona-history",
    ),
]
