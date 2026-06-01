from __future__ import annotations

import hashlib
import json

import pytest
from django.contrib import admin
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings

from django_external_api_sink.admin import ExternalApiHitAdmin, ExternalApiHitFileInline
from django_external_api_sink.models import ExternalApiHit, ExternalApiHitFile


@pytest.fixture(autouse=True)
def media_root(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


@pytest.mark.django_db
def test_json_request_is_captured(client):
    payload = {
        "document_id": "ABC123",
        "token": "secret-token",
        "nested": {"api_key": "secret-key", "safe": "value"},
    }

    response = client.post(
        "/__sink/documents?source=test",
        data=json.dumps(payload),
        content_type="application/json",
    )

    hit = ExternalApiHit.objects.get()
    assert response.status_code == 200
    assert response.json()["captured_id"] == hit.pk
    assert hit.method == "POST"
    assert hit.path == "/documents"
    assert hit.query_string == "source=test"
    assert hit.body_json == {
        "document_id": "ABC123",
        "token": "***masked***",
        "nested": {"api_key": "***masked***", "safe": "value"},
    }
    assert hit.body_truncated is False
    assert hit.response_body["captured_id"] == hit.pk


@pytest.mark.django_db
def test_multipart_request_with_file_is_captured(client):
    file_content = b"example pdf bytes"
    uploaded_file = SimpleUploadedFile(
        "example.pdf",
        file_content,
        content_type="application/pdf",
    )

    response = client.post(
        "/__sink/documents",
        data={"document_id": "ABC123", "file": uploaded_file},
    )

    hit = ExternalApiHit.objects.get()
    captured_file = ExternalApiHitFile.objects.get()
    assert response.status_code == 200
    assert hit.form_data == {"document_id": ["ABC123"]}
    assert captured_file.hit == hit
    assert captured_file.field_name == "file"
    assert captured_file.original_name == "example.pdf"
    assert captured_file.content_type == "application/pdf"
    assert captured_file.size == len(file_content)
    assert captured_file.sha256 == hashlib.sha256(file_content).hexdigest()
    assert captured_file.file.name


@pytest.mark.django_db
@override_settings(EXTERNAL_API_SINK_SENSITIVE_HEADERS=["X-Custom-Secret"])
def test_sensitive_headers_are_masked(client):
    client.get(
        "/__sink/headers",
        HTTP_AUTHORIZATION="Bearer secret",
        HTTP_X_API_KEY="secret-api-key",
        HTTP_X_CUSTOM_SECRET="custom-secret",
        HTTP_X_PUBLIC_HEADER="visible",
    )

    hit = ExternalApiHit.objects.get()
    assert hit.headers["Authorization"] == "***masked***"
    assert hit.headers["X-Api-Key"] == "***masked***"
    assert hit.headers["X-Custom-Secret"] == "***masked***"
    assert hit.headers["X-Public-Header"] == "visible"


@pytest.mark.django_db
def test_sink_status_query_param_changes_response_status(client):
    response = client.get("/__sink/fail?__sink_status=503")

    hit = ExternalApiHit.objects.get()
    assert response.status_code == 503
    assert response.json()["status"] == 503
    assert hit.response_status == 503


@pytest.mark.django_db
@override_settings(EXTERNAL_API_SINK_DEFAULT_STATUS=202)
def test_invalid_status_override_falls_back_to_default(client):
    response = client.get("/__sink/fail?__sink_status=999")

    hit = ExternalApiHit.objects.get()
    assert response.status_code == 202
    assert response.json()["status"] == 202
    assert hit.response_status == 202


@pytest.mark.django_db
@override_settings(EXTERNAL_API_SINK_MAX_BODY_SIZE=5)
def test_body_truncation_works_for_oversized_body(client):
    response = client.post(
        "/__sink/large",
        data="abcdefghij",
        content_type="text/plain",
    )

    hit = ExternalApiHit.objects.get()
    assert response.status_code == 200
    assert hit.body_text == "abcde"
    assert hit.body_truncated is True
    assert hit.body_json is None


@pytest.mark.django_db
def test_urlencoded_form_request_is_captured_as_form_data(client):
    response = client.post(
        "/__sink/form",
        data="document_id=ABC123&token=secret-token",
        content_type="application/x-www-form-urlencoded",
    )

    hit = ExternalApiHit.objects.get()
    assert response.status_code == 200
    assert hit.form_data == {
        "document_id": ["ABC123"],
        "token": "***masked***",
    }
    assert hit.body_text == ""


@pytest.mark.django_db
@override_settings(EXTERNAL_API_SINK_MAX_BODY_SIZE=5)
def test_form_data_truncation_marks_hit(client):
    response = client.post(
        "/__sink/form",
        data="document_id=ABCDEFGHIJ",
        content_type="application/x-www-form-urlencoded",
    )

    hit = ExternalApiHit.objects.get()
    assert response.status_code == 200
    assert hit.form_data == {"document_id": ["ABCDE"]}
    assert hit.body_truncated is True


def test_admin_classes_are_importable_and_registered():
    assert ExternalApiHit in admin.site._registry
    assert isinstance(admin.site._registry[ExternalApiHit], ExternalApiHitAdmin)
    assert ExternalApiHitFileInline.model is ExternalApiHitFile
