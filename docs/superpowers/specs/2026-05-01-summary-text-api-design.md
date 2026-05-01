# Summary Text API Design

## Goal
Build a small FastAPI service that accepts a block of text, sends it to Gemini through LangChain, and returns:

- a short summary
- exactly 3 key action items
- structured JSON only

The project must be developed and tested in Docker so the development environment matches the test environment.

## Scope

### In scope

- One HTTP endpoint: `POST /summarize`
- One Python service layer for prompt construction and provider calls
- One provider integration for Gemini through LangChain
- Docker-based development and test workflow using both `Dockerfile` and `docker-compose`
- JSON request validation and response normalization
- Pydantic-based validation of the request and response schema

### Out of scope

- Authentication
- Persistence or databases
- Background jobs or queues
- Multiple providers
- Streaming responses
- Additional endpoints such as health checks

## User Flow

1. Client sends a text block to `POST /summarize`.
2. FastAPI validates that the input is present and non-empty.
3. The service builds a Gemini prompt that asks for a short summary and 3 action items.
4. Gemini returns structured content.
5. The service validates and normalizes the output.
6. The API returns JSON with the summary and action items.

## API Contract

### Request

`POST /summarize`

```json
{
  "text": "long block of text to summarize"
}
```

Rules:

- `text` is required.
- `text` must be a non-empty string.
- The service may reject empty or whitespace-only input with a `400` response.

### Request Schema

`SummarizeRequest`

```json
{
  "text": "string"
}
```

Field rules:

- `text`: required `string`
- `text`: must not be empty
- `text`: must not be whitespace-only

### Response

```json
{
  "summary": "short summary here",
  "action_items": [
    "action item 1",
    "action item 2",
    "action item 3"
  ]
}
```

Rules:

- `summary` is a concise plain-text string.
- `action_items` is always an array of exactly 3 strings.
- The API returns JSON only, with no raw provider payload.

### Response Schema

`SummarizeResponse`

```json
{
  "summary": "string",
  "action_items": [
    "string",
    "string",
    "string"
  ]
}
```

Field rules:

- `summary`: required `string`
- `action_items`: required array of strings
- `action_items`: must contain exactly 3 items
- no extra top-level fields in the public response

## Architecture

### FastAPI app

The app owns the HTTP interface and request validation. It should remain thin and delegate all provider work to the service layer.

### SummaryService

The service is the core application logic. It is responsible for:

- validating and preparing the input text
- building the Gemini prompt
- invoking the LangChain-backed provider client
- validating the returned shape
- converting provider output into the public API response model
- retrying once if the parsed response does not contain exactly 3 action items

### GeminiClient

The provider wrapper isolates Gemini-specific details such as SDK usage, API key handling, and response parsing. LangChain is used here as the abstraction for calling Gemini. This keeps provider code out of the route handler and makes future provider changes less invasive.

### Pydantic models

Pydantic models define the request and response schemas. They enforce the public contract, constrain the JSON shape, and validate that `action_items` is exactly a 3-item list.

The implementation should use dedicated models named `SummarizeRequest` and `SummarizeResponse` so the request and response contracts remain explicit in the codebase.

## Gemini Prompting

The prompt should instruct the model to return a short summary and exactly 3 action items based only on the provided text. The service should prefer a structured response format that is easy to parse reliably.

The prompt must discourage:

- extra commentary
- markdown wrappers
- numbering outside the requested 3 action items
- speculative content not grounded in the input

If the first parsed result does not satisfy the schema or does not contain exactly 3 action items, the service should retry one time with a corrective prompt that emphasizes the required JSON shape.

## Error Handling

### Validation errors

- `400 Bad Request` when `text` is missing, blank, or invalid.

### Provider failures

- `502 Bad Gateway` when Gemini is unavailable, times out, or returns malformed output that cannot be normalized.
- `502 Bad Gateway` after the single retry still fails to produce a valid 3-item response.

### Unexpected failures

- `500 Internal Server Error` for any unhandled server-side error.

The API should not expose provider stack traces or raw SDK errors in the response body.

## Docker-Only Development And Testing

The project must not rely on the local Python environment for development or testing.

### Dockerfile

The `Dockerfile` should define the application runtime image and include everything required to run the API inside a container.

### docker-compose

`docker-compose` should provide a repeatable local workflow for:

- running the API container
- passing environment variables such as the Gemini API key
- running tests in the same container image or an equivalent test service

### Environment variables

The service should read provider credentials from environment variables rather than hardcoding secrets.

## Delivery Sequence

The implementation should follow this order:

1. scaffold the project structure and Docker-based development environment
2. ask the user to provide the Gemini API key before model-dependent execution
3. implement the DeepEval prompt evaluation first and refine the prompt until it passes
4. implement the API integration and the remaining application code
5. implement the Playwright end-to-end test
6. treat the Playwright E2E test passing as the feature-complete signal

## Testing Strategy

Testing should stay focused and limited to the core behavior. The project does not require mock-based unit tests.

### Required tests

- DeepEval-based prompt evaluation to verify the prompt consistently produces a summary and exactly 3 action items
- Playwright end-to-end test that exercises `POST /summarize` against the running Dockerized service

### DeepEval Dataset

The DeepEval evaluation should use 5 input samples:

1. meeting notes with decisions and action items
2. project status update with blockers and owners
3. customer feedback with complaints and feature requests
4. email thread with mixed intent and multiple paragraphs
5. long article or memo with denser, more abstract content

Each sample should assert:

- the output summary is non-empty
- `action_items` is present
- `action_items` contains exactly 3 items
- each action item is grounded in the source text and actionable

### E2E Test Cases

The Playwright end-to-end test suite should cover:

1. happy path request with realistic text, expecting `200 OK`, a non-empty summary, and exactly 3 action items
2. validation failure with empty or whitespace-only `text`, expecting `400 Bad Request`

### Test Artifacts

Both test workflows should persist their results to files:

- DeepEval results should be written to a file under `artifacts/` or an equivalent tracked output directory
- Playwright results should be written to a file under `artifacts/` or an equivalent tracked output directory

The exact filenames can be finalized during implementation, but the spec requires that both evaluation outputs are saved to disk and can be inspected after the test run.

### Acceptance Criteria

- the end-to-end test passes against the real API
- the API returns a summary and exactly 3 action items
- the Dockerized test environment is used for the acceptance path
- the DeepEval prompt evaluation passes for the target prompt
- the Playwright e2e test passes against the real API
- both DeepEval and Playwright test results are saved to disk
- the feature is considered complete only after the Playwright E2E test passes

### Test boundary

Tests should run in Docker and should not depend on a locally installed Python interpreter, local packages, or a host-specific setup.

## Acceptance Criteria

- `POST /summarize` accepts text input and returns structured JSON.
- The response includes a short summary and exactly 3 action items.
- Gemini is used as the live model provider.
- LangChain is used as the model-call abstraction.
- Pydantic enforces the request and response schema, including `action_items` length.
- The app is built with FastAPI in Python.
- Development and testing are performed through Docker and docker-compose.
- No extra endpoints are required.
- The end-to-end test is the primary acceptance gate.
- Playwright is used for the end-to-end API test.
- DeepEval is implemented before the API integration work.
- The Gemini API key is requested after project scaffolding and before model execution.

## Open Decisions

- Which LangChain and Gemini adapter package versions to use will be selected during implementation based on current compatibility and installation simplicity.
- The exact container command used for test execution will be finalized when the implementation plan is written.
