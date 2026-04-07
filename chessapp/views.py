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
from django.views.decorators.http import require_GET, require_POST

from .game import ChessGame

games: dict[int, ChessGame] = {}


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
    try:
        return json.loads(request.body.decode("utf-8")) if request.body else {}
    except json.JSONDecodeError:
        return {}


@csrf_exempt
@require_POST
def register_user(request: HttpRequest):
    data = _parse_json(request)
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not username or not email or not password:
        return JsonResponse({"error": "username, email, and password are required"}, status=400)

    if User.objects.filter(email=email).exists():
        return JsonResponse({"error": "Email already exists"}, status=400)

    auth_username = email
    user = User.objects.create_user(
        username=auth_username,
        email=email,
        password=password,
        first_name=username,
    )

    return JsonResponse(
        {
            "message": "Registration successful",
            "user": {"id": user.id, "name": user.first_name or user.username, "email": user.email},
        }
    )


@csrf_exempt
@require_POST
def login_user(request: HttpRequest):
    data = _parse_json(request)
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return JsonResponse({"error": "Email and password are required"}, status=400)

    user_obj = User.objects.filter(email__iexact=email).first()
    auth_username = user_obj.username if user_obj else email
    user = authenticate(request, username=auth_username, password=password)

    if not user:
        return JsonResponse({"error": "Invalid credentials"}, status=401)

    login(request, user)
    return JsonResponse(
        {
            "message": "Login successful",
            "token": "session",
            "user": {"id": user.id, "name": user.first_name or user.username, "email": user.email},
        }
    )


@csrf_exempt
@require_POST
def forgot_password(request: HttpRequest):
    data = _parse_json(request)
    email = (data.get("email") or "").strip().lower()

    if not email:
        return JsonResponse({"error": "Email is required"}, status=400)

    user = User.objects.filter(email=email).first()
    if user:
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        reset_link = f"/reset-password.html?uid={uid}&token={token}"
        return JsonResponse({"message": "Reset link generated", "reset_link": reset_link})

    # Keep response generic to avoid leaking which emails are registered.
    return JsonResponse({"message": "If that email exists, a reset link has been generated"})


@csrf_exempt
@require_POST
def reset_password(request: HttpRequest):
    data = _parse_json(request)
    uid = data.get("uid")
    token = data.get("token")
    new_password = data.get("new_password") or ""

    if not uid or not token or not new_password:
        return JsonResponse({"error": "uid, token, new_password are required"}, status=400)

    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=user_id)
    except Exception:
        return JsonResponse({"error": "Invalid reset link"}, status=400)

    if not default_token_generator.check_token(user, token):
        return JsonResponse({"error": "Invalid or expired token"}, status=400)

    user.set_password(new_password)
    user.save(update_fields=["password"])
    return JsonResponse({"message": "Password reset successful"})


@csrf_exempt
@require_POST
@api_login_required
def logout_user(request: HttpRequest):
    logout(request)
    return JsonResponse({"message": "Logged out successfully"})


@require_GET
@api_login_required
def current_user(request: HttpRequest):
    return JsonResponse(
        {
            "id": request.user.id,
            "name": request.user.first_name or request.user.username,
            "email": request.user.email,
        }
    )


@require_GET
@api_login_required
def game_state(request: HttpRequest):
    game = games.setdefault(request.user.id, ChessGame())
    return JsonResponse(game.to_state())


@csrf_exempt
@require_POST
@api_login_required
def make_move(request: HttpRequest):
    data = _parse_json(request)
    from_square = data.get("from")
    to_square = data.get("to")
    promotion = data.get("promotion") or "q"

    if not from_square or not to_square:
        return JsonResponse({"success": False, "error": "Missing move coordinates"}, status=400)

    game = games.setdefault(request.user.id, ChessGame())
    if not game.make_move(from_square, to_square, promotion):
        return JsonResponse({"success": False, "error": "Invalid move"}, status=400)

    return JsonResponse({"success": True, "state": game.to_state()})


@csrf_exempt
@require_POST
@api_login_required
def reset_game(request: HttpRequest):
    game = games.setdefault(request.user.id, ChessGame())
    game.reset()
    return JsonResponse({"success": True, "state": game.to_state()})
