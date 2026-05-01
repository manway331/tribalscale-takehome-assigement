# Summary API

Docker-first FastAPI scaffold for text summarization with Gemini, LangChain, Pydantic, DeepEval, and Playwright.

## Development Start

1. Copy [`.env.example`](./.env.example) to `.env`.
2. Set `GEMINI_API_KEY` in `.env`.
3. Build the Docker image with `scripts/build.ps1`.
4. Start the API with `scripts/run-api.ps1`.
5. Run prompt evaluation with `scripts/run-deepeval.ps1`.
6. Run the API acceptance checks with `scripts/run-e2e.ps1`.

## Recommended Workflow

Use the PowerShell helpers in `scripts/`:

- `scripts/build.ps1` - build the Docker image once
- `scripts/run-api.ps1` - start the API container from the existing image
- `scripts/run-deepeval.ps1` - run the DeepEval prompt evaluation
- `scripts/run-e2e.ps1` - run the Playwright-backed E2E checks
- `scripts/run-all.ps1` - build, start the API, then run both test suites

## What You Need

- Docker Desktop
- PowerShell
- A valid `GEMINI_API_KEY`

## Project Layout

- `src/summary_api/` - application code
- `tests/deepeval/` - DeepEval dataset, runner, and prompt-quality test
- `tests/e2e/` - Playwright-backed acceptance checks
- `scripts/` - PowerShell helpers for the main workflows
- `artifacts/` - saved test output

## Outputs

- DeepEval results are written to `artifacts/deepeval-results.json`
- E2E results are written to `artifacts/playwright-results.json`

## Notes

- The API is exposed on the Docker network as `http://api:8000`.
- `docker-compose.yml` uses the named image `summary-api:latest`.
- The repository uses Docker for development and testing; do not rely on a local Python environment.
