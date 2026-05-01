from __future__ import annotations

import json
import os
from pathlib import Path
import time

from playwright.sync_api import sync_playwright


API_BASE_URL = os.getenv("API_BASE_URL", "http://api:8000")
RESULTS_PATH = Path("artifacts/playwright-results.json")
READY_TIMEOUT_SECONDS = 30


def post_summarize(text: str) -> tuple[int, dict[str, object]]:
    playwright = sync_playwright().start()
    request = playwright.request.new_context(base_url=API_BASE_URL)
    try:
        response = request.post(
            "/summarize",
            headers={"Content-Type": "application/json"},
            data=json.dumps({"text": text}),
        )
        return response.status, response.json()
    finally:
        request.dispose()
        playwright.stop()


def wait_for_api_ready() -> None:
    deadline = time.monotonic() + READY_TIMEOUT_SECONDS
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            status, _body = post_summarize(" ")
            if status in {400, 502}:
                return
        except Exception as exc:  # noqa: BLE001
            last_error = exc
        time.sleep(1)

    if last_error is not None:
        raise last_error
    raise TimeoutError("API did not become ready in time.")


def main() -> None:
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)

    report = {"passed": [], "failed": []}

    wait_for_api_ready()

    happy_text = (
        "Weekly project update stating that the API integration is blocked by missing credentials, "
        "the frontend is ready for integration, and the backend schema is finalized."
    )
    blank_text = "   "

    try:
        status, body = post_summarize(happy_text)
        assert status == 200
        assert body["summary"]
        assert len(body["action_items"]) == 3
        report["passed"].append(
            {
                "case": "happy_path",
                "status": status,
                "summary": body["summary"],
                "action_items": body["action_items"],
            },
        )
    except Exception as exc:  # noqa: BLE001
        report["failed"].append({"case": "happy_path", "error": str(exc)})

    try:
        status, body = post_summarize(blank_text)
        assert status == 400
        report["passed"].append(
            {
                "case": "validation_failure",
                "status": status,
                "detail": body.get("detail"),
            },
        )
    except Exception as exc:  # noqa: BLE001
        report["failed"].append({"case": "validation_failure", "error": str(exc)})

    RESULTS_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if report["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
