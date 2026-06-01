from django.apps import AppConfig


class ExternalApiSinkConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "django_external_api_sink"
    verbose_name = "External API Sink"
