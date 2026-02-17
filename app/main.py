from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

import asyncpg
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.db import close_pool, create_pool, fetch_jobs
from app.models import JobResult, Query
from app.query_parser import parse
from app.sql_builder import build_query

# --- Lifespan: manage pool across app lifetime ---


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = await create_pool()
    yield
    await close_pool(app.state.pool)


app = FastAPI(lifespan=lifespan)


# --- Exception handlers ---


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


# --- Endpoint ---


@app.post("/query", response_model=list[JobResult])
async def query_jobs(body: Query, request: Request) -> list[dict[str, Any]]:
    # Early return: validate pool is available
    pool: asyncpg.Pool | None = getattr(request.app.state, "pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail="Database pool not available")

    # Parse AST → IR
    node = parse(body.model_dump(exclude_none=True))

    # IR → SQL + params
    sql, params = build_query(node)

    # Execute and return
    rows = await fetch_jobs(pool, sql, *params)
    return [dict(row) for row in rows]
