from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from config.throttles import IPScopedRateThrottle

from .serializers import RegisterSerializer


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([IPScopedRateThrottle])
@csrf_protect
def Register_view(request):
    serializer = RegisterSerializer(data=request.data)

    serializer.is_valid(raise_exception=True)

    user = serializer.save()

    return Response(
        {"id": user.id, "username": user.username}, status=status.HTTP_201_CREATED
    )


Register_view.cls.throttle_scope = "register"


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([IPScopedRateThrottle])
@csrf_protect
def Login_view(request):
    username = request.data.get("username")
    password = request.data.get("password")

    user = authenticate(request, username=username, password=password)

    if user is None:
        return Response(
            {"error": "Invalid username or password"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    login(request, user)

    return Response({"message": "login successful", "username": user.username})


Login_view.cls.throttle_scope = "login"


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def Logout_view(request):
    logout(request)

    return Response({"message": "Logged out successfully"})


@ensure_csrf_cookie
@api_view(["GET"])
@permission_classes([AllowAny])
def csrf_view(request):
    return Response({"detail": "csrf cookie set"})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def current_user_view(request):
    return Response({"id": request.user.id, "username": request.user.username})
