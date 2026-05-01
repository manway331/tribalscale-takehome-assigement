from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TYPE_CHECKING

from deepeval import assert_test
from deepeval.metrics.base_metric import BaseMetric
from deepeval.test_case import LLMTestCase
from deepeval.test_case.llm_test_case import LLMTestCaseParams

from src.summary_api.config import get_settings

if TYPE_CHECKING:
    from src.summary_api.service import SummaryService


ROOT_DIR = Path(__file__).resolve().parents[2]
DATASET_PATH = Path(__file__).with_name("dataset.jsonl")
RESULTS_PATH = ROOT_DIR / "artifacts" / "deepeval-results.json"
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "its",
    "of",
    "on",
    "or",
    "that",
    "the",
    "their",
    "this",
    "to",
    "with",
}


class SummaryContractMetric(BaseMetric):
    """Deterministic DeepEval metric for the summary JSON contract."""

    def __init__(self, threshold: float = 1.0) -> None:
        self.threshold = threshold
        self._required_params = [
            LLMTestCaseParams.INPUT,
            LLMTestCaseParams.ACTUAL_OUTPUT,
        ]
        self.score = None
        self.reason = None
        self.success = None
        self.async_mode = False
        self.verbose_mode = False
        self.include_reason = False

    @staticmethod
    def _content_tokens(text: str) -> set[str]:
        tokens = {
            token.strip(".,:;!?()[]{}\"'").lower()
            for token in text.split()
        }
        return {token for token in tokens if len(token) > 3 and token not in STOPWORDS}

    def _evaluate(self, test_case: LLMTestCase) -> tuple[float, str]:
        actual_output = (test_case.actual_output or "").strip()
        if not actual_output:
            return 0.0, "Output was empty."

        try:
            payload = json.loads(actual_output)
        except json.JSONDecodeError:
            return 0.0, "Output was not valid JSON."

        if not isinstance(payload, dict):
            return 0.0, "Output was not a JSON object."

        if set(payload) != {"summary", "action_items"}:
            return 0.0, "Output must contain only summary and action_items."

        summary = payload.get("summary")
        action_items = payload.get("action_items")
        if not isinstance(summary, str) or not summary.strip():
            return 0.0, "Summary was empty."
        if "\n" in summary or "```" in summary:
            return 0.0, "Summary contained markdown."
        if not isinstance(action_items, list) or len(action_items) != 3:
            return 0.0, "Action items must contain exactly 3 items."

        cleaned_items: list[str] = []
        for item in action_items:
            if not isinstance(item, str) or not item.strip():
                return 0.0, "One or more action items were empty."
            if "\n" in item or "```" in item:
                return 0.0, "One or more action items contained markdown."
            cleaned_items.append(item.strip())

        if len(set(cleaned_items)) != 3:
            return 0.0, "Action items must be distinct."

        input_tokens = self._content_tokens(str(test_case.input))
        output_tokens = self._content_tokens(
            " ".join([summary, *cleaned_items]),
        )
        overlap = len(input_tokens & output_tokens)
        if input_tokens and overlap < 4:
            return 0.0, "Output was not sufficiently grounded in the input."

        return 1.0, "Output matched the summary contract."

    def measure(
        self,
        test_case: LLMTestCase,
        _show_indicator: bool = True,
        _in_component: bool = False,
        _log_metric_to_confident: bool = True,
    ) -> float:
        score, reason = self._evaluate(test_case)
        self.score = score
        self.reason = reason
        self.success = self.score >= self.threshold
        return self.score

    async def a_measure(
        self,
        test_case: LLMTestCase,
        _show_indicator: bool = True,
        _in_component: bool = False,
        _log_metric_to_confident: bool = True,
    ) -> float:
        return self.measure(
            test_case,
            _show_indicator=_show_indicator,
            _in_component=_in_component,
            _log_metric_to_confident=_log_metric_to_confident,
        )

    def is_successful(self) -> bool:
        return bool(self.success)


def load_dataset_records() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for line in DATASET_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        records.append(json.loads(line))
    return records


def create_service() -> SummaryService:
    from src.summary_api.gemini_client import GeminiClient
    from src.summary_api.service import SummaryService

    settings = get_settings()
    model_name = settings.model_name
    if model_name.startswith("gemini-1.5-"):
        model_name = "gemini-2.5-flash"
    return SummaryService(
        GeminiClient(
            api_key=settings.gemini_api_key,
            model_name=model_name,
        ),
    )


def summarize_record(
    record: dict[str, Any],
    service: SummaryService | None = None,
) -> SummarizeResponse:
    active_service = service or create_service()
    return active_service.summarize_text(str(record["input"]))


def evaluate_record(
    record: dict[str, Any],
    service: SummaryService | None = None,
) -> dict[str, Any]:
    response = summarize_record(record, service=service)
    test_case = LLMTestCase(
        input=str(record["input"]),
        actual_output=response.model_dump_json(),
        expected_output=json.dumps(record["expected_output"]),
    )
    metric = SummaryContractMetric()

    assert_test(test_case, [metric], run_async=False)
    return {
        "input": test_case.input,
        "expected_output": record["expected_output"],
        "actual_output": response.model_dump(),
        "score": metric.score,
        "success": metric.success,
        "reason": metric.reason,
    }


def main() -> None:
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)

    report = {
        "sample_count": 5,
        "passed": [],
        "failed": [],
    }
    service = create_service()

    for record in load_dataset_records():
        try:
            report["passed"].append(evaluate_record(record, service=service))
        except Exception as exc:  # noqa: BLE001
            report["failed"].append(
                {
                    "input": record["input"],
                    "expected_output": record["expected_output"],
                    "error": str(exc),
                },
            )

    RESULTS_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
