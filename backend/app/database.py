"""Async PostgreSQL connection pool using asyncpg."""

import asyncpg
import logging
from app.config import settings

logger = logging.getLogger(__name__)

# Global connection pool
_pool: asyncpg.Pool | None = None


async def get_pool() -> asyncpg.Pool:
    """Get or create the global connection pool."""
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(
            dsn=settings.database_url,
            min_size=2,
            max_size=20,
            command_timeout=30,
        )
        logger.info("Database connection pool created")
    return _pool


async def close_pool() -> None:
    """Close the global connection pool."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
        logger.info("Database connection pool closed")


async def get_connection():
    """Acquire a connection from the pool (async context manager)."""
    pool = await get_pool()
    return pool.acquire()


async def get_logs_table_expr(conn, tenant_filter: str | None) -> str:
    """
    Returns the table expression for the logs table.
    If tenant_filter is specified, returns `"{tenant_filter}".logs`.
    If tenant_filter is None (Admin), returns a UNION ALL query across all tenant schemas.
    """
    if tenant_filter:
        return f'"{tenant_filter}".logs'
        
    # Get all tenant names
    tenants = await conn.fetch("SELECT name FROM tenants")
    if not tenants:
        return '"default".logs'  # fallback
        
    parts = [f'SELECT * FROM "{t["name"]}".logs' for t in tenants]
    return "(" + " UNION ALL ".join(parts) + ")"
