"""Application service layer for text summarization."""

from __future__ import annotations

import json
from collections.abc import Mapping

from pydantic import ValidationError

from .config import get_settings
from .gemini_client import GeminiClient
from .models import SummarizeResponse
from .prompt import build_retry_prompt, build_summary_prompt


class GeminiResponseError(RuntimeError):
    """Raised when Gemini returns output that cannot be converted safely."""


class GeminiProviderError(RuntimeError):
    """Raised when the Gemini provider call itself fails."""


class SummaryService:
    """Coordinates prompt generation and provider calls."""

    def __init__(self, client: GeminiClient) -> None:
        self._client = client

    def summarize_text(self, text: str) -> SummarizeResponse:
        """Summarize text and retry once when action items are not exactly 3."""
        first_output = self._call_provider(build_summary_prompt(text))
        try:
            first_payload = self._parse_payload(first_output)
            if self._has_exactly_three_action_items(first_payload):
                return self._build_response(first_payload)
        except GeminiResponseError:
            pass

        retry_output = self._call_provider(build_retry_prompt(text, first_output))
        retry_payload = self._parse_payload(retry_output)
        if not self._has_exactly_three_action_items(retry_payload):
            raise GeminiResponseError(
                "Gemini output did not contain exactly 3 action items after retry.",
            )
        return self._build_response(retry_payload)

    def _call_provider(self, prompt: str) -> str:
        try:
            return self._client.summarize(prompt)
        except Exception as exc:  # noqa: BLE001 - provider errors should surface as 502s
            raise GeminiProviderError("Gemini provider call failed.") from exc

    @staticmethod
    def _parse_payload(output: str) -> dict[str, object]:
        try:
            payload = json.loads(SummaryService._extract_json_blob(output))
        except json.JSONDecodeError as exc:
            raise GeminiResponseError("Gemini output was not valid JSON.") from exc

        if not isinstance(payload, dict):
            raise GeminiResponseError("Gemini output must be a JSON object.")

        return payload

    @staticmethod
    def _extract_json_blob(output: str) -> str:
        stripped = output.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            if len(lines) >= 2 and lines[-1].strip().startswith("```"):
                stripped = "\n".join(lines[1:-1]).strip()
            else:
                stripped = "\n".join(lines[1:]).strip()

        start = stripped.find("{")
        end = stripped.rfind("}")
        if start != -1 and end != -1 and end > start:
            return stripped[start : end + 1]
        return stripped

    @staticmethod
    def _has_exactly_three_action_items(payload: Mapping[str, object]) -> bool:
        action_items = payload.get("action_items")
        return isinstance(action_items, list) and len(action_items) == 3

    @staticmethod
    def _build_response(payload: Mapping[str, object]) -> SummarizeResponse:
        try:
            return SummarizeResponse.model_validate(payload)
        except ValidationError as exc:
            raise GeminiResponseError("Gemini output did not match the response schema.") from exc


def create_default_service() -> SummaryService:
    """Create the default service wiring from environment settings."""
    settings = get_settings()
    return SummaryService(
        GeminiClient(
            api_key=settings.gemini_api_key,
            model_name=settings.model_name,
        ),
    )
