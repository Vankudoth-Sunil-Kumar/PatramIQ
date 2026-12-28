"""HTTP client wrapper for PatramIQ FastAPI backend."""

from __future__ import annotations

import os
from typing import Any

import httpx

API_BASE_URL = os.environ.get("PATRAMIQ_API_URL", "http://127.0.0.1:8000").rstrip("/")


def api_get(path: str, params: dict[str, Any] | None = None) -> Any:
    with httpx.Client(timeout=30.0) as client:
        resp = client.get(f"{API_BASE_URL}{path}", params=params)
        resp.raise_for_status()
        return resp.json()


def api_post(path: str, json_body: dict[str, Any] | None = None) -> Any:
    with httpx.Client(timeout=60.0) as client:
        resp = client.post(f"{API_BASE_URL}{path}", json=json_body)
        resp.raise_for_status()
        return resp.json()


def api_upload_pdf(filename: str, content: bytes, collection: str) -> Any:
    with httpx.Client(timeout=120.0) as client:
        resp = client.post(
            f"{API_BASE_URL}/api/v1/documents/upload",
            files={"file": (filename, content, "application/pdf")},
            data={"collection": collection},
        )
        resp.raise_for_status()
        return resp.json()


def api_delete(path: str) -> None:
    with httpx.Client(timeout=30.0) as client:
        resp = client.delete(f"{API_BASE_URL}{path}")
        resp.raise_for_status()


def page_image_url(document_id: str, page_number: int) -> str:
    return f"{API_BASE_URL}/api/v1/documents/{document_id}/pages/{page_number}/image"
