from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("index.html", views.home, name="index"),
    path("login.html", views.login_page, name="login_page"),
    path("register.html", views.register_page, name="register_page"),
    path("forgot-password.html", views.forgot_password_page, name="forgot_password_page"),
    path("reset-password.html", views.reset_password_page, name="reset_password_page"),
    path("chess.html", views.chess_page, name="chess_page"),
    path("api/register", views.register_user, name="register_user"),
   #path("api/register/", views.register_user, name="register_user_slash"),
    path("api/login", views.login_user, name="login_user"),
    #path("api/login/", views.login_user, name="login_user_slash"),
    path("api/logout", views.logout_user, name="logout_user"),
   # path("api/logout/", views.logout_user, name="logout_user_slash"),
    path("api/forgot-password", views.forgot_password, name="forgot_password"),
   # path("api/forgot-password/", views.forgot_password, name="forgot_password_slash"),
    path("api/reset-password", views.reset_password, name="reset_password"),
   # path("api/reset-password/", views.reset_password, name="reset_password_slash"),
    path("api/user/me", views.current_user, name="current_user"),
   # path("api/user/me/", views.current_user, name="current_user_slash"),
    path("users/", views.register_user, name="legacy_register_user"),
    path("users/login/", views.login_user, name="legacy_login_user"),
    path("gameState", views.game_state, name="game_state"),
    path("move", views.make_move, name="make_move"),
    path("reset", views.reset_game, name="reset_game"),
]
