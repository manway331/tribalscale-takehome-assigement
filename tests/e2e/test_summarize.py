from __future__ import annotations

import json
import os
import time

from playwright.sync_api import sync_playwright


API_BASE_URL = os.getenv("API_BASE_URL", "http://api:8000")
READY_TIMEOUT_SECONDS = 30


def _request_context():
    playwright = sync_playwright().start()
    request = playwright.request.new_context(base_url=API_BASE_URL)
    return playwright, request


def _wait_for_api_ready() -> None:
    deadline = time.monotonic() + READY_TIMEOUT_SECONDS
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        playwright, request = _request_context()
        try:
            response = request.post(
                "/summarize",
                headers={"Content-Type": "application/json"},
                data=json.dumps({"text": " "}),
            )
            if response.status in {400, 502}:
                return
        except Exception as exc:  # noqa: BLE001
            last_error = exc
        finally:
            request.dispose()
            playwright.stop()
        time.sleep(1)

    if last_error is not None:
        raise last_error
    raise TimeoutError("API did not become ready in time.")


def _post_summarize(text: str):
    _wait_for_api_ready()
    playwright, request = _request_context()
    try:
        response = request.post(
            "/summarize",
            headers={"Content-Type": "application/json"},
            data=json.dumps({"text": text}),
        )
        body = response.json()
        return response.status, body
    finally:
        request.dispose()
        playwright.stop()


def test_summarize_returns_structured_json() -> None:
    status, body = _post_summarize(
        "Weekly project update stating that the API integration is blocked by missing credentials, the frontend is ready for integration, and the backend schema is finalized.",
    )
    assert status == 200
    assert body["summary"]
    assert len(body["action_items"]) == 3
    assert all(isinstance(item, str) and item.strip() for item in body["action_items"])


def test_summarize_rejects_empty_text() -> None:
    status, body = _post_summarize("   ")
    assert status == 400
    assert "detail" in body
