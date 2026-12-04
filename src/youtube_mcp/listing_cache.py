"""Cross-process cache for bounded public search and browse results."""

from contextlib import contextmanager
import json
import sqlite3
import time

from .caption_cache import database

FRESH_SECONDS = 300
STALE_SECONDS = 24 * 60 * 60


@contextmanager
def listings():
    with database() as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS listings " "(key TEXT PRIMARY KEY, saved REAL, data TEXT)"
        )
        yield connection


def read_listing(key: str) -> tuple[dict, int] | None:
    try:
        now = time.time()
        with listings() as connection:
            row = connection.execute(
                "SELECT saved, data FROM listings WHERE key=? AND saved>?",
                (key, now - STALE_SECONDS),
            ).fetchone()
        if row:
            return json.loads(row[1]), max(0, int(now - row[0]))
    except (OSError, sqlite3.Error, ValueError):
        pass
    return None


def write_listing(key: str, data: dict) -> None:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    if len(payload.encode()) > 256 * 1024:
        return
    try:
        with listings() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO listings VALUES (?, ?, ?)", (key, time.time(), payload)
            )
            connection.execute(
                "DELETE FROM listings WHERE key IN "
                "(SELECT key FROM listings ORDER BY saved DESC LIMIT -1 OFFSET 128)"
            )
    except (OSError, sqlite3.Error):
        pass
