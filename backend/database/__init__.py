"""
Database package interface.

Exposes connection pool management, table initialization,
generic queries, and request insertion for all services.
"""

# ── Pool management ──────────────────────────────
from .pool import init_pool, close_pool, get_pool

# ── Table initialization ────────────────────────
from .schema import init_tables

# ── Generic queries ────────────────────────────
from .queries import fetch_all, fetch_count

# ── Dispatcher (insert request) ────────────────
from .dispatcher import insert_request