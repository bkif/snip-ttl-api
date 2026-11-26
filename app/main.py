"""FastAPI application for ephemeral code and secret snippets."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI, HTTPException, Response, status

from app.database import SnippetDatabase
from app.schemas import (
    HealthResponse,
    SnippetCreateRequest,
    SnippetCreateResponse,
    SnippetReadResponse,
)

DB_PATH = os.environ.get("SNIP_DB_PATH", "snippets.db")
db = SnippetDatabase(DB_PATH)


async def _purge_loop() -> None:
    while True:
        await asyncio.sleep(30)
        db.purge_expired()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = asyncio.create_task(_purge_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="Snip TTL API", version="1.0.0", lifespan=lifespan)


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    purged = db.purge_expired()
    return HealthResponse(status="ok", purged_expired=purged)


@app.post(
    "/snippets",
    response_model=SnippetCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_snippet(payload: SnippetCreateRequest) -> SnippetCreateResponse:
    record = db.create_snippet(
        content=payload.content,
        language=payload.language,
        ttl_seconds=payload.ttl_seconds,
        burn_after_read=payload.burn_after_read,
    )
    return SnippetCreateResponse(**record)


@app.get("/snippets/{snippet_id}", response_model=SnippetReadResponse)
def read_snippet(snippet_id: str) -> SnippetReadResponse:
    outcome, data = db.get_snippet(snippet_id)
    if outcome == "not_found":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Snippet not found",
        )
    if outcome == "expired":
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Snippet has expired",
        )
    assert data is not None
    return SnippetReadResponse(**data)


@app.delete("/snippets/{snippet_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_snippet(snippet_id: str) -> Response:
    deleted = db.delete_snippet(snippet_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Snippet not found",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
