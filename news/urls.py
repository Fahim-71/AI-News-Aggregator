from django.urls import path

from . import api, views

urlpatterns = [
    # server-rendered pages
    path("", views.article_list, name="article_list"),
    path("refresh/", views.refresh, name="refresh"),
    path("ask/", views.ask, name="ask"),
    path("app/", views.spa, name="spa"),  # React frontend
    # REST API (used by the React frontend)
    path("api/me/", api.me),
    path("api/auth/register/", api.register),
    path("api/auth/login/", api.login_view),
    path("api/auth/logout/", api.logout_view),
    path("api/articles/", api.articles),
    path("api/articles/<int:pk>/bookmark/", api.toggle_bookmark),
    path("api/ask/", api.ask),
    path("api/refresh/", api.refresh),
]
