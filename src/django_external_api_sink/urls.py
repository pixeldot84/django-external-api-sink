from django.urls import path

from .views import external_api_sink

app_name = "django_external_api_sink"

urlpatterns = [
    path("", external_api_sink, name="sink-root"),
    path("<path:path>", external_api_sink, name="sink"),
]
