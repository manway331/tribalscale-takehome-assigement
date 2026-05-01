"""Gemini client wrapper backed by LangChain."""

from __future__ import annotations

from typing import Any

from langchain_google_genai import ChatGoogleGenerativeAI


class GeminiClient:
    """Provider adapter for Gemini through LangChain."""

    def __init__(self, api_key: str | None, model_name: str) -> None:
        self._api_key = api_key
        self._model_name = model_name
        self._llm: ChatGoogleGenerativeAI | None = None

    def _get_llm(self) -> ChatGoogleGenerativeAI:
        if self._llm is None:
            if not self._api_key:
                raise RuntimeError("GEMINI_API_KEY is required to call Gemini.")
            self._llm = ChatGoogleGenerativeAI(
                model=self._model_name,
                google_api_key=self._api_key,
                temperature=0,
            )
        return self._llm

    @staticmethod
    def _coerce_text(content: Any) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict) and "text" in item:
                    parts.append(str(item["text"]))
                else:
                    parts.append(str(item))
            return "".join(parts)
        return str(content)

    def summarize(self, prompt: str) -> str:
        """Return Gemini's raw response text for the supplied prompt."""
        response = self._get_llm().invoke(prompt)
        return self._coerce_text(response.content).strip()
