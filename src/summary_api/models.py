"""Pydantic models for request and response payloads."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class SummarizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    text: str = Field(min_length=1)


class SummarizeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: Annotated[str, Field(min_length=1)]
    action_items: list[Annotated[str, Field(min_length=1)]] = Field(
        min_length=3,
        max_length=3,
    )
