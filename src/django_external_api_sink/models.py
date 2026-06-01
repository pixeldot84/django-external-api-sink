from __future__ import annotations

import uuid

from django.db import models


class ExternalApiHit(models.Model):
    capture_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    method = models.CharField(max_length=16)
    path = models.TextField()
    query_string = models.TextField(blank=True)
    full_path = models.TextField(blank=True)

    content_type = models.TextField(blank=True)
    headers = models.JSONField(default=dict, blank=True)
    form_data = models.JSONField(default=dict, blank=True)
    body_json = models.JSONField(null=True, blank=True)
    body_text = models.TextField(blank=True)
    body_truncated = models.BooleanField(default=False)

    remote_addr = models.GenericIPAddressField(null=True, blank=True)
    meta = models.JSONField(default=dict, blank=True)

    response_status = models.PositiveSmallIntegerField(default=200)
    response_body = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["created_at"], name="eas_hit_created_at_idx"),
            models.Index(fields=["method"], name="eas_hit_method_idx"),
            models.Index(fields=["response_status"], name="eas_hit_response_status_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.created_at:%Y-%m-%d %H:%M:%S} {self.method} {self.path}"


class ExternalApiHitFile(models.Model):
    hit = models.ForeignKey(
        ExternalApiHit,
        related_name="files",
        on_delete=models.CASCADE,
    )

    field_name = models.CharField(max_length=255)
    original_name = models.CharField(max_length=512)
    content_type = models.CharField(max_length=255, blank=True)
    size = models.PositiveBigIntegerField(default=0)
    file = models.FileField(upload_to="external-api-sink/%Y/%m/%d/")
    sha256 = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.original_name
