from django.urls import path
from drf_spectacular.views import SpectacularAPIView

from apps.accounts.api import CsrfView, LoginView, LogoutView, MeView
from apps.assets.api import (
    AssetDetailView,
    AssetListView,
    CompleteView,
    DownloadView,
    PartUrlView,
    UsageView,
)

urlpatterns = [
    path("schema", SpectacularAPIView.as_view(), name="schema"),
    path("auth/csrf", CsrfView.as_view()),
    path("auth/login", LoginView.as_view()),
    path("auth/logout", LogoutView.as_view()),
    path("auth/me", MeView.as_view()),
    path("assets/usage", UsageView.as_view()),
    path("assets", AssetListView.as_view()),
    path("assets/<uuid:asset_id>/part-url", PartUrlView.as_view()),
    path("assets/<uuid:asset_id>/complete", CompleteView.as_view()),
    path("assets/<uuid:asset_id>/download-url", DownloadView.as_view()),
    path("assets/<uuid:asset_id>", AssetDetailView.as_view()),
]
