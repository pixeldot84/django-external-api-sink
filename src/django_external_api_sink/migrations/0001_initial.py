# Generated manually for django-external-api-sink 0.1.0

import uuid
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="ExternalApiHit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("capture_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("method", models.CharField(max_length=16)),
                ("path", models.TextField()),
                ("query_string", models.TextField(blank=True)),
                ("full_path", models.TextField(blank=True)),
                ("content_type", models.TextField(blank=True)),
                ("headers", models.JSONField(blank=True, default=dict)),
                ("form_data", models.JSONField(blank=True, default=dict)),
                ("body_json", models.JSONField(blank=True, null=True)),
                ("body_text", models.TextField(blank=True)),
                ("body_truncated", models.BooleanField(default=False)),
                ("remote_addr", models.GenericIPAddressField(blank=True, null=True)),
                ("meta", models.JSONField(blank=True, default=dict)),
                ("response_status", models.PositiveSmallIntegerField(default=200)),
                ("response_body", models.JSONField(blank=True, default=dict)),
            ],
            options={
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(fields=["created_at"], name="eas_hit_created_at_idx"),
                    models.Index(fields=["method"], name="eas_hit_method_idx"),
                    models.Index(fields=["response_status"], name="eas_hit_response_status_idx"),
                ],
            },
        ),
        migrations.CreateModel(
            name="ExternalApiHitFile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("field_name", models.CharField(max_length=255)),
                ("original_name", models.CharField(max_length=512)),
                ("content_type", models.CharField(blank=True, max_length=255)),
                ("size", models.PositiveBigIntegerField(default=0)),
                ("file", models.FileField(upload_to="external-api-sink/%Y/%m/%d/")),
                ("sha256", models.CharField(blank=True, max_length=64)),
                (
                    "hit",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="files",
                        to="django_external_api_sink.externalapihit",
                    ),
                ),
            ],
            options={
                "ordering": ["id"],
            },
        ),
    ]
