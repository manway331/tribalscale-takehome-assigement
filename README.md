# Summary API

Docker-first FastAPI scaffold for text summarization with Gemini, LangChain, Pydantic, DeepEval, and Playwright.

## Workflow

Use the PowerShell helpers in `scripts/`:

- `scripts/build.ps1` - build the Docker image
- `scripts/run-api.ps1` - start the API container
- `scripts/run-deepeval.ps1` - run the DeepEval prompt evaluation
- `scripts/run-e2e.ps1` - run the Playwright-backed E2E checks
- `scripts/run-all.ps1` - build, start the API, then run both test suites

## Environment

Set `GEMINI_API_KEY` in `.env` before running the workflow scripts.
