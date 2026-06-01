from __future__ import annotations

from django.contrib import admin
from django.utils.html import format_html

from .models import ExternalApiHit, ExternalApiHitFile


class ExternalApiHitFileInline(admin.TabularInline):
    model = ExternalApiHitFile
    extra = 0
    readonly_fields = (
        "field_name",
        "original_name",
        "content_type",
        "size",
        "sha256",
        "file_link",
    )
    fields = readonly_fields
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    @admin.display(description="File")
    def file_link(self, obj: ExternalApiHitFile):
        if not obj.file:
            return ""
        return format_html('<a href="{}" target="_blank">download</a>', obj.file.url)


@admin.register(ExternalApiHit)
class ExternalApiHitAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "method",
        "short_path",
        "response_status",
        "content_type",
        "file_count",
    )
    list_filter = (
        "method",
        "response_status",
        "created_at",
        "body_truncated",
    )
    search_fields = (
        "path",
        "query_string",
        "full_path",
        "body_text",
        "capture_id",
    )
    readonly_fields = (
        "capture_id",
        "created_at",
        "method",
        "path",
        "query_string",
        "full_path",
        "content_type",
        "headers",
        "form_data",
        "body_json",
        "body_text",
        "body_truncated",
        "remote_addr",
        "meta",
        "response_status",
        "response_body",
    )
    fieldsets = (
        (
            "Request",
            {"fields": ("capture_id", "created_at", "method", "path", "query_string", "full_path")},
        ),
        (
            "Content",
            {
                "fields": (
                    "content_type",
                    "headers",
                    "form_data",
                    "body_json",
                    "body_text",
                    "body_truncated",
                ),
            },
        ),
        ("Response", {"fields": ("response_status", "response_body")}),
        ("Meta", {"fields": ("remote_addr", "meta")}),
    )
    inlines = [ExternalApiHitFileInline]
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    @admin.display(description="Path")
    def short_path(self, obj: ExternalApiHit) -> str:
        if len(obj.path) <= 80:
            return obj.path
        return obj.path[:77] + "..."

    @admin.display(description="Files")
    def file_count(self, obj: ExternalApiHit) -> int:
        return obj.files.count()
