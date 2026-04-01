import asyncpg
from config import DATABASE_URL

_pool: asyncpg.Pool | None = None

async def init_pool():
    global _pool
    _pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)

async def get_pool():
    if _pool is None:
        raise RuntimeError("Database pool not initialized")
    return _pool

async def close_pool():
    global _pool
    if _pool:
        await _pool.close()
        _pool = None