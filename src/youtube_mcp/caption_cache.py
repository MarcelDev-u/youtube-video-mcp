"""Small per-user cache of normalized captions shared by local MCP processes."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
import time

MAX_TRACKS = 48
MAX_BYTES_PER_TRACK = 2 * 1024 * 1024
TRACK_TTL = 6 * 60 * 60


@contextmanager
def database():
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    directory = base / "youtube-video-mcp"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    connection = sqlite3.connect(directory / "captions.sqlite3", timeout=1)
    try:
        with connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS captions "
                "(video TEXT, source TEXT, language TEXT, saved REAL, cues TEXT, "
                "PRIMARY KEY (video, source, language))"
            )
            yield connection
    finally:
        connection.close()


def read_caption_cache(key: tuple[str, str, str]) -> list[dict] | None:
    try:
        with database() as connection:
            row = connection.execute(
                "SELECT cues FROM captions WHERE video=? AND source=? AND language=? AND saved>?",
                (*key, time.time() - TRACK_TTL),
            ).fetchone()
        return json.loads(row[0]) if row else None
    except (OSError, sqlite3.Error, ValueError):
        return None


def write_caption_cache(key: tuple[str, str, str], cues: list[dict]) -> None:
    text = json.dumps(cues, ensure_ascii=False, separators=(",", ":"))
    if len(text.encode()) > MAX_BYTES_PER_TRACK:
        return
    try:
        with database() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO captions VALUES (?, ?, ?, ?, ?)", (*key, time.time(), text)
            )
            connection.execute(
                "DELETE FROM captions WHERE rowid IN "
                "(SELECT rowid FROM captions ORDER BY saved DESC LIMIT -1 OFFSET ?)",
                (MAX_TRACKS,),
            )
    except (OSError, sqlite3.Error):
        pass
