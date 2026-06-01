from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from django.conf import settings

DEFAULT_SENSITIVE_HEADERS = {
    "authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "api-key",
    "proxy-authorization",
}

DEFAULT_SENSITIVE_BODY_KEYS = {
    "password",
    "token",
    "access_token",
    "refresh_token",
    "secret",
    "client_secret",
    "api_key",
    "apikey",
}


def get_setting(name: str, default: Any) -> Any:
    return getattr(settings, name, default)


def _as_setting_items(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    try:
        return list(value)
    except TypeError:
        return [value]


def get_sensitive_headers() -> set[str]:
    configured = get_setting("EXTERNAL_API_SINK_SENSITIVE_HEADERS", [])
    headers = set(DEFAULT_SENSITIVE_HEADERS)
    headers.update(str(item).lower() for item in _as_setting_items(configured))
    return headers


def get_sensitive_body_keys() -> set[str]:
    configured = get_setting("EXTERNAL_API_SINK_SENSITIVE_BODY_KEYS", [])
    keys = set(DEFAULT_SENSITIVE_BODY_KEYS)
    keys.update(str(item).lower() for item in _as_setting_items(configured))
    return keys


def get_max_body_size() -> int:
    try:
        max_size = int(get_setting("EXTERNAL_API_SINK_MAX_BODY_SIZE", 100_000))
    except (TypeError, ValueError):
        return 100_000
    return max(max_size, 0)


def mask_headers(headers: Mapping[str, str]) -> dict[str, str]:
    sensitive = get_sensitive_headers()
    masked: dict[str, str] = {}

    for key, value in headers.items():
        if key.lower() in sensitive:
            masked[key] = "***masked***"
        else:
            masked[key] = value

    return masked


def mask_json(value: Any) -> Any:
    sensitive_keys = get_sensitive_body_keys()

    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if str(key).lower() in sensitive_keys:
                result[key] = "***masked***"
            else:
                result[key] = mask_json(item)
        return result

    if isinstance(value, list):
        return [mask_json(item) for item in value]

    return value


def decode_limited_body(raw_body: bytes) -> tuple[str, bool]:
    max_size = get_max_body_size()
    truncated = len(raw_body) > max_size
    selected = raw_body[:max_size]
    return decode_body(selected), truncated


def decode_body(raw_body: bytes) -> str:
    return raw_body.decode("utf-8", errors="replace")


def truncate_form_data(form_data: Mapping[str, list[str]]) -> tuple[dict[str, list[str]], bool]:
    max_size = get_max_body_size()
    remaining = max_size
    truncated = False
    limited: dict[str, list[str]] = {}

    for key, values in form_data.items():
        limited_values = []
        for value in values:
            text = str(value)
            encoded_size = len(text.encode("utf-8"))
            if encoded_size <= remaining:
                limited_values.append(text)
                remaining -= encoded_size
                continue

            if remaining > 0:
                limited_values.append(text.encode("utf-8")[:remaining].decode("utf-8", errors="ignore"))
                remaining = 0
            else:
                limited_values.append("")
            truncated = True
        limited[key] = limited_values

    return limited, truncated


def read_limited_request_body(request) -> tuple[bytes, bool]:
    max_size = get_max_body_size()
    raw_body = request.read(max_size + 1)

    if len(raw_body) <= max_size:
        return raw_body, False

    return raw_body[:max_size], True


def parse_json_body(raw_body: bytes) -> Any | None:
    if not raw_body:
        return None

    try:
        return json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def uploaded_file_sha256(uploaded_file) -> str:
    hasher = hashlib.sha256()

    for chunk in uploaded_file.chunks():
        hasher.update(chunk)

    try:
        uploaded_file.seek(0)
    except (AttributeError, OSError):
        pass

    return hasher.hexdigest()


def requested_status(request) -> int:
    configured_default = _valid_status_or_default(
        get_setting("EXTERNAL_API_SINK_DEFAULT_STATUS", 200),
        200,
    )

    raw_status = request.GET.get("__sink_status") or request.headers.get(
        "X-External-Api-Sink-Status",
    )
    if raw_status is None:
        return configured_default

    return _valid_status_or_default(raw_status, configured_default)


def _valid_status_or_default(raw_status: Any, default: int) -> int:
    try:
        status = int(raw_status)
    except (TypeError, ValueError):
        return default

    if 100 <= status <= 599:
        return status

    return default
