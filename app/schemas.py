"""Pydantic v2 request and response schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SnippetCreateRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=50_000)
    language: str = Field(default="text", pattern=r"^[a-z0-9_-]{1,32}$")
    ttl_seconds: int = Field(default=3600, ge=1, le=604_800)
    burn_after_read: bool = Field(default=False)


class SnippetCreateResponse(BaseModel):
    id: str
    language: str
    burn_after_read: bool
    created_at: float
    expires_at: float


class SnippetReadResponse(BaseModel):
    id: str
    content: str
    language: str
    burn_after_read: bool
    created_at: float
    expires_at: float


class HealthResponse(BaseModel):
    status: str
    purged_expired: int
