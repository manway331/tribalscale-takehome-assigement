"""FastAPI application entry point."""

from fastapi import Depends, FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .models import SummarizeRequest, SummarizeResponse
from .service import (
    GeminiProviderError,
    GeminiResponseError,
    SummaryService,
    create_default_service,
)


def get_summary_service() -> SummaryService:
    """Return the default summary service."""
    return create_default_service()


def create_app() -> FastAPI:
    """Create the API application."""
    app = FastAPI(title="Summary API", version="0.1.0")

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation_error(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": exc.errors()},
        )

    @app.exception_handler(GeminiResponseError)
    async def handle_gemini_response_error(
        _request: Request,
        exc: GeminiResponseError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={"detail": str(exc)},
        )

    @app.exception_handler(GeminiProviderError)
    async def handle_gemini_provider_error(
        _request: Request,
        _exc: GeminiProviderError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={"detail": "Gemini provider call failed."},
        )

    @app.post("/summarize", response_model=SummarizeResponse)
    def summarize(
        request: SummarizeRequest,
        service: SummaryService = Depends(get_summary_service),
    ) -> SummarizeResponse:
        return service.summarize_text(request.text)

    return app


app = create_app()
