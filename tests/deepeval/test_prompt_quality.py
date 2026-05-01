from __future__ import annotations

import json

import pytest
from deepeval import assert_test
from deepeval.test_case import LLMTestCase

from src.summary_api.prompt import build_retry_prompt, build_summary_prompt
from tests.deepeval.run import SummaryContractMetric, load_dataset_records


def test_dataset_has_five_samples() -> None:
    assert len(load_dataset_records()) == 5


@pytest.mark.parametrize("record", load_dataset_records())
def test_expected_output_matches_summary_schema(record: dict[str, object]) -> None:
    test_case = LLMTestCase(
        input=str(record["input"]),
        actual_output=json.dumps(record["expected_output"]),
        expected_output=json.dumps(record["expected_output"]),
    )
    metric = SummaryContractMetric()

    assert_test(test_case, [metric], run_async=False)


def test_prompt_contract_mentions_json_and_three_items() -> None:
    prompt = build_summary_prompt("Example input")
    retry_prompt = build_retry_prompt("Example input", "{\"summary\": \"x\"}")

    assert "Return one JSON object only" in prompt
    assert "exactly 3 distinct, actionable next steps" in prompt
    assert "Do not include markdown, code fences, explanations, or any extra keys." in prompt
    assert "Return one JSON object only" in retry_prompt
    assert "exactly 3 distinct, actionable next steps" in retry_prompt
