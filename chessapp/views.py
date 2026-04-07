import json
from functools import wraps

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.http import HttpRequest, JsonResponse
from django.shortcuts import render
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.csrf import csrf_exempt
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .game import ChessGame

games: dict[int, ChessGame] = {}


class ErrorSerializer(serializers.Serializer):
    error = serializers.CharField()


class MessageSerializer(serializers.Serializer):
    message = serializers.CharField()


class UserSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    email = serializers.EmailField()


class RegisterRequestSerializer(serializers.Serializer):
    username = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField()


class RegisterResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    user = UserSerializer()


class LoginRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()


class LoginResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    token = serializers.CharField()
    user = UserSerializer()


class ForgotPasswordRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ForgotPasswordResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    reset_link = serializers.CharField(required=False)


class ResetPasswordRequestSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField()


class MoveRequestSerializer(serializers.Serializer):
    from_square = serializers.CharField(source="from")
    to = serializers.CharField()
    promotion = serializers.CharField(required=False)


class GameStateResponseSerializer(serializers.Serializer):
    board = serializers.ListField(child=serializers.CharField(), required=False)
    turn = serializers.CharField(required=False)
    selectedSquare = serializers.CharField(required=False, allow_null=True)
    validMoves = serializers.ListField(child=serializers.CharField(), required=False)
    status = serializers.CharField(required=False)
    isCheck = serializers.BooleanField(required=False)
    isCheckmate = serializers.BooleanField(required=False)
    isStalemate = serializers.BooleanField(required=False)


class MoveResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    error = serializers.CharField(required=False)
    state = GameStateResponseSerializer(required=False)


def api_login_required(view_func):
    @wraps(view_func)
    def _wrapped(request: HttpRequest, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Unauthorized"}, status=401)
        return view_func(request, *args, **kwargs)

    return _wrapped


def home(request: HttpRequest):
    return render(request, "index.html")


def login_page(request: HttpRequest):
    return render(request, "login.html")


def register_page(request: HttpRequest):
    return render(request, "register.html")


def forgot_password_page(request: HttpRequest):
    return render(request, "forgot_password.html")


def reset_password_page(request: HttpRequest):
    return render(request, "reset_password.html")


def chess_page(request: HttpRequest):
    return render(request, "chess.html")


def _parse_json(request: HttpRequest) -> dict:
    if hasattr(request, "data") and isinstance(request.data, dict):
        return dict(request.data)
    try:
        return json.loads(request.body.decode("utf-8")) if request.body else {}
    except json.JSONDecodeError:
        return {}


@csrf_exempt
@extend_schema(
    tags=["Auth"],
    request=RegisterRequestSerializer,
    responses={200: RegisterResponseSerializer, 400: ErrorSerializer},
)
@api_view(["POST"])
@permission_classes([AllowAny])
def register_user(request: HttpRequest):
    data = _parse_json(request)
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not username or not email or not password:
        return Response({"error": "username, email, and password are required"}, status=400)

    if User.objects.filter(email=email).exists():
        return Response({"error": "Email already exists"}, status=400)

    auth_username = email
    user = User.objects.create_user(
        username=auth_username,
        email=email,
        password=password,
        first_name=username,
    )

    return Response(
        {
            "message": "Registration successful",
            "user": {"id": user.id, "name": user.first_name or user.username, "email": user.email},
        }
    )


@csrf_exempt
@extend_schema(
    tags=["Auth"],
    request=LoginRequestSerializer,
    responses={200: LoginResponseSerializer, 400: ErrorSerializer, 401: ErrorSerializer},
)
@api_view(["POST"])
@permission_classes([AllowAny])
def login_user(request: HttpRequest):
    data = _parse_json(request)
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return Response({"error": "Email and password are required"}, status=400)

    user_obj = User.objects.filter(email__iexact=email).first()
    auth_username = user_obj.username if user_obj else email
    user = authenticate(request, username=auth_username, password=password)

    if not user:
        return Response({"error": "Invalid credentials"}, status=401)

    login(request, user)
    return Response(
        {
            "message": "Login successful",
            "token": "session",
            "user": {"id": user.id, "name": user.first_name or user.username, "email": user.email},
        }
    )


@csrf_exempt
@extend_schema(
    tags=["Auth"],
    request=ForgotPasswordRequestSerializer,
    responses={200: ForgotPasswordResponseSerializer, 400: ErrorSerializer},
)
@api_view(["POST"])
@permission_classes([AllowAny])
def forgot_password(request: HttpRequest):
    data = _parse_json(request)
    email = (data.get("email") or "").strip().lower()

    if not email:
        return Response({"error": "Email is required"}, status=400)

    user = User.objects.filter(email=email).first()
    if user:
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        reset_link = f"/reset-password.html?uid={uid}&token={token}"
        return Response({"message": "Reset link generated", "reset_link": reset_link})

    # Keep response generic to avoid leaking which emails are registered.
    return Response({"message": "If that email exists, a reset link has been generated"})


@csrf_exempt
@extend_schema(
    tags=["Auth"],
    request=ResetPasswordRequestSerializer,
    responses={200: MessageSerializer, 400: ErrorSerializer},
)
@api_view(["POST"])
@permission_classes([AllowAny])
def reset_password(request: HttpRequest):
    data = _parse_json(request)
    uid = data.get("uid")
    token = data.get("token")
    new_password = data.get("new_password") or ""

    if not uid or not token or not new_password:
        return Response({"error": "uid, token, new_password are required"}, status=400)

    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=user_id)
    except Exception:
        return Response({"error": "Invalid reset link"}, status=400)

    if not default_token_generator.check_token(user, token):
        return Response({"error": "Invalid or expired token"}, status=400)

    user.set_password(new_password)
    user.save(update_fields=["password"])
    return Response({"message": "Password reset successful"})


@csrf_exempt
@extend_schema(tags=["Auth"], request=None, responses={200: MessageSerializer, 401: ErrorSerializer})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_user(request: HttpRequest):
    logout(request)
    return Response({"message": "Logged out successfully"})


@extend_schema(tags=["User"], request=None, responses={200: UserSerializer, 401: ErrorSerializer})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def current_user(request: HttpRequest):
    return Response(
        {
            "id": request.user.id,
            "name": request.user.first_name or request.user.username,
            "email": request.user.email,
        }
    )


@extend_schema(tags=["Game"], request=None, responses={200: GameStateResponseSerializer, 401: ErrorSerializer})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def game_state(request: HttpRequest):
    game = games.setdefault(request.user.id, ChessGame())
    return Response(game.to_state())


@csrf_exempt
@extend_schema(
    tags=["Game"],
    request=MoveRequestSerializer,
    responses={200: MoveResponseSerializer, 400: MoveResponseSerializer, 401: ErrorSerializer},
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def make_move(request: HttpRequest):
    data = _parse_json(request)
    from_square = data.get("from")
    to_square = data.get("to")
    promotion = data.get("promotion") or "q"

    if not from_square or not to_square:
        return Response({"success": False, "error": "Missing move coordinates"}, status=400)

    game = games.setdefault(request.user.id, ChessGame())
    if not game.make_move(from_square, to_square, promotion):
        return Response({"success": False, "error": "Invalid move"}, status=400)

    return Response({"success": True, "state": game.to_state()})


@csrf_exempt
@extend_schema(tags=["Game"], request=None, responses={200: MoveResponseSerializer, 401: ErrorSerializer})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def reset_game(request: HttpRequest):
    game = games.setdefault(request.user.id, ChessGame())
    game.reset()
    return Response({"success": True, "state": game.to_state()})
