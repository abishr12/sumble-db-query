import os
from typing import Any

import asyncpg


def get_db_config() -> dict[str, Any]:
    """Read PostgreSQL config from environment. Raises if required vars missing."""
    host = os.environ.get("PGHOST")
    port = os.environ.get("PGPORT", "5432")
    user = os.environ.get("PGUSER")
    password = os.environ.get("PGPASSWORD")
    database = os.environ.get("PGDATABASE")
    if not all([host, user, password, database]):
        raise ValueError(
            "Missing required DB env: PGHOST, PGUSER, PGPASSWORD, PGDATABASE must be set"
        )
    return {
        "host": host,
        "port": int(port),
        "user": user,
        "password": password,
        "database": database,
    }


async def create_pool(min_size: int = 2, max_size: int = 10) -> asyncpg.Pool:
    """Build an asyncpg connection pool from env config."""
    config = get_db_config()
    return await asyncpg.create_pool(
        host=config["host"],
        port=config["port"],
        user=config["user"],
        password=config["password"],
        database=config["database"],
        min_size=min_size,
        max_size=max_size,
        command_timeout=60,
    )


async def fetch_jobs(pool: asyncpg.Pool, sql: str, *args: Any) -> list[asyncpg.Record]:
    """Run a read-only query and return all rows. Caller passes the built SQL and params."""
    if not pool:
        raise ValueError("Pool is not initialized")
    async with pool.acquire() as conn:
        return await conn.fetch(sql, *args)


async def close_pool(pool: asyncpg.Pool | None) -> None:
    """Close the pool. Safe to call with None."""
    if pool is None:
        return
    await pool.close()
