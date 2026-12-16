from django.conf import settings
from django.http import FileResponse, HttpResponse, JsonResponse


def frontend_view(request):
    index_path = settings.FRONTEND_DIST / "index.html"

    if not index_path.is_file():
        return HttpResponse("Frontend build is unavailable", status=503)
    return FileResponse(index_path.open("rb"), content_type="text/html")


def health_view(request):
    return JsonResponse({"status": "ok"})
