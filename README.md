# django-external-api-sink

Reusable Django app for capturing mocked external API calls, including file uploads, and
showing them in Django Admin.

Use it in DEV/STAGING when an external provider has no useful sandbox, but testers still
need to inspect exactly what your application would send.

## What It Captures

- HTTP method, path after the mounted sink prefix, and query string
- Content type and selected request metadata
- Request headers with sensitive values masked
- JSON body when possible, with common secret keys masked
- Text body for non-form requests, truncated at `EXTERNAL_API_SINK_MAX_BODY_SIZE`
- Multipart and URL-encoded form fields
- Uploaded files with original name, field name, content type, size, stored file, and SHA-256
- Fake response status and body returned to the caller

## Installation

Install from a GitHub tag:

```bash
python -m pip install "django-external-api-sink @ git+https://github.com/pixeldot84/django-external-api-sink.git@v0.1.0"
```

For local development:

```bash
git clone git@github.com:pixeldot84/django-external-api-sink.git
cd django-external-api-sink
python -m pip install -e ".[dev]"
```

## Django Settings

Add the app only in DEV/STAGING settings:

```python
INSTALLED_APPS += [
    "django_external_api_sink",
]

EXTERNAL_API_SINK_ENABLED = True
EXTERNAL_API_SINK_MAX_BODY_SIZE = 100_000
EXTERNAL_API_SINK_DEFAULT_STATUS = 200
EXTERNAL_API_SINK_DEFAULT_RESPONSE = {
    "ok": True,
    "mock": True,
}
```

Run migrations:

```bash
python manage.py migrate django_external_api_sink
```

Optional settings:

```python
EXTERNAL_API_SINK_SENSITIVE_HEADERS = ["X-Custom-Secret"]
EXTERNAL_API_SINK_SENSITIVE_BODY_KEYS = ["private_token"]
```

These extend the built-in masks for headers such as `Authorization`, `Cookie`,
`X-API-Key`, `API-Key`, and `Proxy-Authorization`.

## URL Configuration

The package never auto-mounts URLs. Include them explicitly only where the sink should be
reachable:

```python
from django.conf import settings
from django.urls import include, path

urlpatterns = [
    # normal application URLs
]

if getattr(settings, "EXTERNAL_API_SINK_ENABLED", False):
    urlpatterns += [
        path(
            "__external-api-sink/provider-x/",
            include("django_external_api_sink.urls"),
        ),
    ]
```

Then point your integration client at the mounted prefix:

```python
EXTERNAL_API_BASE_URL = "https://dev.example.com/__external-api-sink/provider-x"
```

## Example JSON Request

```bash
curl -X POST \
  "http://localhost:8000/__external-api-sink/provider-x/documents?source=test" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer secret" \
  -d '{"document_id": "ABC123", "token": "secret-token"}'
```

The response includes the stored record ID:

```json
{
  "ok": true,
  "mock": true,
  "captured_id": 123,
  "status": 200
}
```

## Example Multipart Request

```bash
curl -X POST \
  "http://localhost:8000/__external-api-sink/provider-x/documents" \
  -F "document_id=ABC123" \
  -F "file=@example.pdf"
```

Uploaded files are stored using the consuming project's configured Django storage.

## Simulating Status Codes

Override the fake response status with a query parameter:

```text
?__sink_status=500
```

Or with a header:

```text
X-External-Api-Sink-Status: 500
```

Only status codes from `100` to `599` are accepted. Invalid overrides fall back to
`EXTERNAL_API_SINK_DEFAULT_STATUS`.

## Django Admin

Open Django Admin and go to **External API Sink > External api hits**.

The admin list shows newest hits first and includes timestamp, method, path, response
status, content type, and uploaded file count. Detail pages are read-only and include
masked headers, body/form data, response data, and inline uploaded files with download
links and SHA-256 checksums.

## Production Safety

This package is intended for DEV/STAGING only. Do not include its URLs in production.
A typical guard in production settings is:

```python
if not DEBUG and EXTERNAL_API_SINK_ENABLED:
    raise RuntimeError("EXTERNAL_API_SINK_ENABLED cannot be enabled outside DEV/STAGING")
```

Place this guard in your project settings rather than inside the package, so management
commands and custom deployment setups remain under your control.

## Self-Calls

If the Django app calls its own sink endpoint during development, run the server with at
least two workers or with threading enabled. A single-threaded development server can
deadlock when it waits for a request to itself.

## Development Checks

```bash
pytest
python -m build
```
