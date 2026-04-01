"""
Generic repository helpers.
Provides reusable insert utilities for service repositories.
"""

from __future__ import annotations

from typing import Sequence
from ..pool import get_pool


async def insert_record(
    table: str,
    columns: Sequence[str],
    values: Sequence,
) -> int:
    """
    Generic insert helper.

    Example:
        await insert_record(
            "referrals",
            ["provider", "reason"],
            ["Dr Smith", "Cardiology"]
        )
    """

    pool = await get_pool()

    col_str = ", ".join(columns)

    placeholders = ", ".join(
        f"${i}" for i in range(1, len(values) + 1)
    )

    query = f"""
        INSERT INTO {table} ({col_str})
        VALUES ({placeholders})
        RETURNING id
    """

    async with pool.acquire() as conn:
        row = await conn.fetchrow(query, *values)
        return row["id"]