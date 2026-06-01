from __future__ import annotations

import json
from collections.abc import Mapping

from django.conf import settings
from django.http import HttpResponseNotFound, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import ExternalApiHit, ExternalApiHitFile
from .utils import (
    decode_body,
    mask_headers,
    mask_json,
    parse_json_body,
    read_limited_request_body,
    requested_status,
    truncate_form_data,
    uploaded_file_sha256,
)


def is_enabled() -> bool:
    return bool(getattr(settings, "EXTERNAL_API_SINK_ENABLED", False))


def default_response_body(captured_id: int, status: int) -> dict:
    configured = getattr(
        settings,
        "EXTERNAL_API_SINK_DEFAULT_RESPONSE",
        {"ok": True, "mock": True},
    )

    if isinstance(configured, Mapping):
        response_body = dict(configured)
    else:
        response_body = {"ok": True, "mock": True}
    response_body["captured_id"] = captured_id
    response_body["status"] = status
    return response_body


def get_request_headers(request) -> dict[str, str]:
    return mask_headers({key: value for key, value in request.headers.items()})


def get_remote_addr(request) -> str | None:
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def is_form_content_type(content_type: str) -> bool:
    normalized = content_type.split(";", 1)[0].lower()
    return normalized.startswith("multipart/") or normalized == "application/x-www-form-urlencoded"


@csrf_exempt
def external_api_sink(request, path: str = ""):
    if not is_enabled():
        return HttpResponseNotFound()

    content_type = request.META.get("CONTENT_TYPE", "") or ""
    response_status = requested_status(request)

    form_data: dict[str, list[str]] = {}
    body_json = None
    body_text = ""
    body_truncated = False

    if is_form_content_type(content_type):
        form_data, body_truncated = truncate_form_data(
            {key: request.POST.getlist(key) for key in request.POST.keys()},
        )
        form_data = mask_json(form_data)
    else:
        raw_body, body_truncated = read_limited_request_body(request)
        parsed_json = None
        if not body_truncated and "json" in content_type.lower():
            parsed_json = parse_json_body(raw_body)

        if parsed_json is not None:
            body_json = mask_json(parsed_json)
            body_text = json.dumps(body_json, ensure_ascii=False, indent=2)
            body_truncated = False
        else:
            body_text = decode_body(raw_body)

    hit = ExternalApiHit.objects.create(
        method=request.method,
        path="/" + path.lstrip("/"),
        query_string=request.META.get("QUERY_STRING", ""),
        full_path=request.get_full_path(),
        content_type=content_type,
        headers=get_request_headers(request),
        form_data=form_data,
        body_json=body_json,
        body_text=body_text,
        body_truncated=body_truncated,
        remote_addr=get_remote_addr(request),
        meta={
            "user_agent": request.META.get("HTTP_USER_AGENT", ""),
        },
        response_status=response_status,
        response_body={},
    )

    for field_name, uploaded_files in request.FILES.lists():
        for uploaded_file in uploaded_files:
            ExternalApiHitFile.objects.create(
                hit=hit,
                field_name=field_name,
                original_name=uploaded_file.name,
                content_type=uploaded_file.content_type or "",
                size=uploaded_file.size,
                file=uploaded_file,
                sha256=uploaded_file_sha256(uploaded_file),
            )

    response_body = default_response_body(captured_id=hit.pk, status=response_status)
    hit.response_status = response_status
    hit.response_body = response_body
    hit.save(update_fields=["response_status", "response_body"])

    return JsonResponse(response_body, status=response_status)
