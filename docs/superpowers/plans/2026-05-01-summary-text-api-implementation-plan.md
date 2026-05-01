# Summary Text API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Docker-first FastAPI service that summarizes text with Gemini via LangChain, validates the schema with Pydantic, refines the prompt with DeepEval, and ships with Playwright E2E acceptance tests.

**Architecture:** A thin FastAPI route delegates to a small service layer. The service uses LangChain to call Gemini, Pydantic to enforce the request/response contract, and a one-time retry when the model output does not contain exactly 3 action items. DeepEval runs first to harden the prompt, then the API integration and Playwright acceptance test follow. All development and testing happen in Docker.

**Tech Stack:** Python, FastAPI, LangChain, Gemini provider integration, Pydantic, DeepEval, Playwright, Docker, docker-compose, pytest.

---

### Task 1: Scaffold the Docker-first project layout

**Files:**
- Create: `pyproject.toml`
- Create: `Dockerfile`
- Create: `docker-compose.yml`
- Create: `.dockerignore`
- Create: `src/summary_api/__init__.py`
- Create: `src/summary_api/main.py`
- Create: `src/summary_api/config.py`
- Create: `src/summary_api/models.py`
- Create: `src/summary_api/service.py`
- Create: `src/summary_api/gemini_client.py`
- Create: `src/summary_api/prompt.py`
- Create: `tests/__init__.py`
- Create: `tests/deepeval/__init__.py`
- Create: `tests/e2e/__init__.py`
- Create: `artifacts/.gitkeep`

- [ ] **Step 1: Create the project skeleton and package entry points**

```text
src/summary_api/main.py
src/summary_api/config.py
src/summary_api/models.py
src/summary_api/service.py
src/summary_api/gemini_client.py
src/summary_api/prompt.py
```

- [ ] **Step 2: Add Docker runtime and compose files**

```text
Dockerfile
docker-compose.yml
.dockerignore
```

- [ ] **Step 3: Add the dependency manifest with the initial stack**

Include FastAPI, Uvicorn, Pydantic, LangChain Gemini integration, DeepEval, Playwright, pytest, and any Docker-friendly test runners in `pyproject.toml`.

- [ ] **Step 4: Verify the container can build**

Run: `docker compose build`
Expected: image builds successfully with no missing file errors.

- [ ] **Step 5: Pause for the Gemini API key**

Do not run model-dependent code yet. Ask the user to provide `GEMINI_API_KEY` after the scaffold is in place.

### Task 2: Define request/response schemas and prompt helpers

**Files:**
- Create/Modify: `src/summary_api/models.py`
- Create: `src/summary_api/prompt.py`
- Create/Modify: `src/summary_api/config.py`

- [ ] **Step 1: Write the request and response models**

```python
from pydantic import BaseModel, Field, ConfigDict


class SummarizeRequest(BaseModel):
    text: str = Field(min_length=1)


class SummarizeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str
    action_items: list[str] = Field(min_length=3, max_length=3)
```

- [ ] **Step 2: Add prompt builders that encode the structured-output contract**

```python
def build_summary_prompt(text: str) -> str:
    return (
        "You are a precise summarization assistant.\n"
        "Return JSON only with exactly these keys: summary, action_items.\n"
        "summary must be short and grounded in the input.\n"
        "action_items must be a JSON array of exactly 3 actionable items grounded in the input.\n"
        "Do not include markdown, code fences, or extra commentary.\n"
        f"Input text:\n{text}"
    )


def build_retry_prompt(text: str, previous_output: str) -> str:
    return (
        "The previous response was invalid because action_items did not contain exactly 3 items.\n"
        "Return JSON only with exactly these keys: summary, action_items.\n"
        "action_items must contain exactly 3 actionable items grounded in the input.\n"
        "Do not include markdown, code fences, or extra commentary.\n"
        f"Input text:\n{text}\nPrevious output:\n{previous_output}"
    )
```

- [ ] **Step 3: Run a quick schema import check inside Docker**

Run: `docker compose run --rm api python -c "from summary_api.models import SummarizeRequest, SummarizeResponse; print('ok')"`
Expected: prints `ok`.

### Task 3: Implement the Gemini client wrapper and service retry logic

**Files:**
- Create/Modify: `src/summary_api/gemini_client.py`
- Create/Modify: `src/summary_api/service.py`
- Create/Modify: `src/summary_api/config.py`

- [ ] **Step 1: Implement the LangChain-backed Gemini client**

```python
from langchain_google_genai import ChatGoogleGenerativeAI


class GeminiClient:
    def __init__(self, api_key: str, model_name: str) -> None:
        self._llm = ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=api_key,
            temperature=0,
        )

    def summarize(self, prompt: str) -> str:
        response = self._llm.invoke(prompt)
        return response.content
```

- [ ] **Step 2: Implement parsing and exact-length enforcement in the service**

```python
def summarize_text(self, text: str) -> SummarizeResponse:
    first_pass = self.client.summarize(build_summary_prompt(text))
    parsed = self._parse_response(first_pass)
    if len(parsed.action_items) != 3:
        retry_pass = self.client.summarize(build_retry_prompt(text, first_pass))
        parsed = self._parse_response(retry_pass)
    return parsed
```

- [ ] **Step 3: Make invalid outputs fail cleanly**

Raise a provider-facing error that the route can translate to `502 Bad Gateway` when output cannot be parsed into `SummarizeResponse`.

- [ ] **Step 4: Verify the service imports and type-checks in Docker**

Run: `docker compose run --rm api python -c "from summary_api.service import SummaryService; print('ok')"`
Expected: prints `ok`.

### Task 4: Implement DeepEval first and refine the prompt

**Files:**
- Create: `tests/deepeval/test_prompt_quality.py`
- Create: `tests/deepeval/dataset.jsonl`
- Create: `tests/deepeval/run.py`
- Create/Modify: `src/summary_api/prompt.py`
- Create/Modify: `src/summary_api/service.py`
- Create/Modify: `docker-compose.yml` to add a test service or command for DeepEval
- Create/Modify: `artifacts/deepeval-results.json`

- [ ] **Step 1: Add the 5-sample DeepEval dataset**

```jsonl
{"input":"Meeting notes covering a product kickoff, including a decision to delay launch by one week and a follow-up list of owners for design, legal, and support tasks.","expected_output":{"summary":"The team delayed launch by one week and assigned follow-up work across design, legal, and support.","action_items":["Update the launch timeline to reflect the one-week delay.","Assign owners for the design review, legal review, and support prep.","Send a revised kickoff recap to all stakeholders."]}}
{"input":"Weekly project update stating that the API integration is blocked by missing credentials, the frontend is ready for integration, and the backend schema is finalized.","expected_output":{"summary":"The project is blocked on credentials while the frontend and backend are otherwise ready.","action_items":["Provide the missing credentials for the API integration.","Begin frontend integration work once the API is available.","Publish the finalized backend schema to the team."]}}
{"input":"Customer feedback saying the signup flow is confusing, password reset is hard to find, and users want clearer status emails after submitting support requests.","expected_output":{"summary":"Customers want a clearer signup flow, easier password reset access, and better support status emails.","action_items":["Simplify the signup flow copy and layout.","Make the password reset option easier to find.","Improve the status email content for support requests."]}}
{"input":"An email thread where marketing asks for a shorter release note, engineering says the release is still on track, and product asks for a final review before publishing.","expected_output":{"summary":"Marketing wants shorter release notes, engineering confirms the release is on track, and product still needs a final review.","action_items":["Shorten the release note draft for marketing.","Complete the final product review before publishing.","Confirm the release timing with engineering."]}}
{"input":"A long internal memo describing quarterly objectives, highlighting inefficiencies in manual reporting, and recommending automation for recurring status checks and stakeholder updates.","expected_output":{"summary":"The memo recommends automating recurring reporting and status updates to reduce manual work.","action_items":["Identify the recurring reports that can be automated.","Design an automation workflow for status checks and updates.","Assign a timeline and owner for the automation effort."]}}
```

- [ ] **Step 2: Write the DeepEval test to assert prompt quality**

```python
import json
from pathlib import Path

import pytest
from deepeval import assert_test
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, SingleTurnParams


@pytest.mark.parametrize(
    "test_case",
    [
        LLMTestCase(
            input="Meeting notes covering a product kickoff, including a decision to delay launch by one week and a follow-up list of owners for design, legal, and support tasks.",
            expected_output="The team delayed launch by one week and assigned follow-up work across design, legal, and support.",
        ),
        LLMTestCase(
            input="Weekly project update stating that the API integration is blocked by missing credentials, the frontend is ready for integration, and the backend schema is finalized.",
            expected_output="The project is blocked on credentials while the frontend and backend are otherwise ready.",
        ),
        LLMTestCase(
            input="Customer feedback saying the signup flow is confusing, password reset is hard to find, and users want clearer status emails after submitting support requests.",
            expected_output="Customers want a clearer signup flow, easier password reset access, and better support status emails.",
        ),
        LLMTestCase(
            input="An email thread where marketing asks for a shorter release note, engineering says the release is still on track, and product asks for a final review before publishing.",
            expected_output="Marketing wants shorter release notes, engineering confirms the release is on track, and product still needs a final review.",
        ),
        LLMTestCase(
            input="A long internal memo describing quarterly objectives, highlighting inefficiencies in manual reporting, and recommending automation for recurring status checks and stakeholder updates.",
            expected_output="The memo recommends automating recurring reporting and status updates to reduce manual work.",
        ),
    ],
)
def test_prompt_quality(test_case: LLMTestCase) -> None:
    metric = GEval(
        name="Summarization quality",
        criteria="Return a concise summary and exactly 3 actionable items grounded in the input.",
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.ACTUAL_OUTPUT,
            SingleTurnParams.EXPECTED_OUTPUT,
        ],
        threshold=0.8,
    )
    assert_test(test_case, [metric])
```

- [ ] **Step 3: Add a small runner that writes DeepEval results to a file**

```python
import json
from pathlib import Path

from deepeval import assert_test
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, SingleTurnParams


def load_cases() -> list[LLMTestCase]:
    return [
        LLMTestCase(
            input="Meeting notes covering a product kickoff, including a decision to delay launch by one week and a follow-up list of owners for design, legal, and support tasks.",
            expected_output="The team delayed launch by one week and assigned follow-up work across design, legal, and support.",
        ),
        LLMTestCase(
            input="Weekly project update stating that the API integration is blocked by missing credentials, the frontend is ready for integration, and the backend schema is finalized.",
            expected_output="The project is blocked on credentials while the frontend and backend are otherwise ready.",
        ),
        LLMTestCase(
            input="Customer feedback saying the signup flow is confusing, password reset is hard to find, and users want clearer status emails after submitting support requests.",
            expected_output="Customers want a clearer signup flow, easier password reset access, and better support status emails.",
        ),
        LLMTestCase(
            input="An email thread where marketing asks for a shorter release note, engineering says the release is still on track, and product asks for a final review before publishing.",
            expected_output="Marketing wants shorter release notes, engineering confirms the release is on track, and product still needs a final review.",
        ),
        LLMTestCase(
            input="A long internal memo describing quarterly objectives, highlighting inefficiencies in manual reporting, and recommending automation for recurring status checks and stakeholder updates.",
            expected_output="The memo recommends automating recurring reporting and status updates to reduce manual work.",
        ),
    ]


def main() -> None:
    report = {"passed": [], "failed": []}
    metric = GEval(
        name="Summarization quality",
        criteria="Return a concise summary and exactly 3 actionable items grounded in the input.",
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.ACTUAL_OUTPUT,
            SingleTurnParams.EXPECTED_OUTPUT,
        ],
        threshold=0.8,
    )
    for test_case in load_cases():
        try:
            assert_test(test_case, [metric])
        except AssertionError as exc:
            report["failed"].append({"input": test_case.input, "error": str(exc)})
        else:
            report["passed"].append(test_case.input)
    Path("artifacts/deepeval-results.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run DeepEval in Docker and inspect the result artifact**

Run: `docker compose run --rm deepeval python -m tests.deepeval.run`
Expected: the evaluation output is written to `artifacts/deepeval-results.json`

- [ ] **Step 5: Refine the prompt until the DeepEval test passes**

Iterate only on the prompt and prompt-adjacent parsing rules until the five cases reliably produce a non-empty summary and exactly 3 actionable items.

- [ ] **Step 6: Freeze the prompt contract**

Keep the prompt concise, structured, and explicit about:

```text
Return JSON only.
summary must be short.
action_items must contain exactly 3 items.
Do not add markdown or commentary.
```

### Task 5: Build the FastAPI endpoint and request validation

**Files:**
- Create/Modify: `src/summary_api/main.py`
- Create/Modify: `src/summary_api/models.py`
- Create/Modify: `src/summary_api/service.py`
- Create/Modify: `src/summary_api/config.py`

- [ ] **Step 1: Add the `POST /summarize` route**

```python
@app.post("/summarize", response_model=SummarizeResponse)
def summarize(request: SummarizeRequest) -> SummarizeResponse:
    return service.summarize_text(request.text)
```

- [ ] **Step 2: Translate validation and provider errors into clean HTTP responses**

Return `400` for invalid input and `502` for provider or parsing failures.

- [ ] **Step 3: Verify the app starts in Docker**

Run: `docker compose up --build api`
Expected: the app starts and serves the summarization endpoint.

### Task 6: Add Playwright end-to-end acceptance tests

**Files:**
- Create: `tests/e2e/test_summarize.py`
- Create: `tests/e2e/run.py`
- Create/Modify: `docker-compose.yml`
- Create/Modify: `artifacts/playwright-results.json`

- [ ] **Step 1: Write the happy-path Playwright test**

```python
def test_summarize_returns_structured_json():
    status, body = _post_summarize("Weekly project update stating that the API integration is blocked by missing credentials, the frontend is ready for integration, and the backend schema is finalized.")
    assert status == 200
    assert body["summary"]
    assert len(body["action_items"]) == 3
```

- [ ] **Step 2: Write the validation failure test**

```python
def test_summarize_rejects_empty_text():
    status, body = _post_summarize("   ")
    assert status == 400
    assert "detail" in body
```

- [ ] **Step 3: Configure Playwright to write results to disk**

Persist the test output under `artifacts/` so the run can be reviewed later.

- [ ] **Step 4: Run the end-to-end suite in Docker**

Run: `docker compose run --rm e2e python -m tests.e2e.run`
Expected: test results are saved to `artifacts/playwright-results.json`

### Task 7: Final verification and handoff

**Files:**
- Modify: `docs/superpowers/specs/2026-05-01-summary-text-api-design.md` only if implementation reveals a spec mismatch
- Optional: create a short `README.md` section for Docker commands if needed

- [ ] **Step 1: Run the full Dockerized test flow**

Run:
`docker compose run --rm deepeval`
`docker compose run --rm e2e`

Expected: both result files are written and both test suites pass.

- [ ] **Step 2: Confirm the feature-complete condition**

The feature is complete only when the Playwright E2E suite passes against the real API.

- [ ] **Step 3: Commit the finished implementation**

Use a commit message that reflects the completed summary API feature and test coverage.

## Spec Coverage Check

- FastAPI single endpoint: covered by Task 5
- Gemini via LangChain: covered by Task 3
- Pydantic request/response schema: covered by Task 2
- Exactly 3 action items: covered by Tasks 2, 3, and 4
- One retry on invalid item count: covered by Task 3
- Docker-first dev/test: covered by Task 1 and Task 7
- DeepEval first: covered by Task 4
- Playwright e2e acceptance gate: covered by Task 6 and Task 7
- Save both test results to file: covered by Tasks 4 and 6
