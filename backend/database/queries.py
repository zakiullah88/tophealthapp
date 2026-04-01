"""
Shared SELECT helpers used by admin dashboards or internal services.
Provides safe generic reads across allowed tables.
"""

from __future__ import annotations

from database.pool import get_pool
from database.schema import TABLE_DDL


ALLOWED_TABLES = set(TABLE_DDL.keys())


async def fetch_all(table: str, status_filter: str | None = None) -> list[dict]:
    """
    Fetch all rows from a table.
    If the table is 'appointments', an optional status filter can be applied.
    """

    if table not in ALLOWED_TABLES:
        raise ValueError(f"Invalid table: {table}")

    pool = await get_pool()

    async with pool.acquire() as conn:

        if table == "appointments" and status_filter:
            rows = await conn.fetch(
                f"""
                SELECT *
                FROM {table}
                WHERE status = $1
                ORDER BY created_at DESC
                """,
                status_filter,
            )

        else:
            rows = await conn.fetch(
                f"""
                SELECT *
                FROM {table}
                ORDER BY created_at DESC
                """
            )

        return [dict(row) for row in rows]


async def fetch_count(table: str) -> int:
    """
    Count rows in a table.
    """

    if table not in ALLOWED_TABLES:
        raise ValueError(f"Invalid table: {table}")

    pool = await get_pool()

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"""
            SELECT COUNT(*) AS cnt
            FROM {table}
            """
        )

        return row["cnt"]