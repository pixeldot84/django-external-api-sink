from __future__ import annotations

from django.urls import include, path

urlpatterns = [
    path("__sink/", include("django_external_api_sink.urls")),
]
