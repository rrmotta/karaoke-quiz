from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from importlib.resources import files
from pathlib import Path


def now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def connect(path: Path | str) -> sqlite3.Connection:
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# Colunas acrescentadas depois da primeira versão do esquema: (tabela, coluna, definição).
_ADDED_COLUMNS = [
    ("channels", "name", "TEXT"),
    ("channels", "language", "TEXT"),
    ("channels", "priority", "INTEGER NOT NULL DEFAULT 3"),
]


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(files("catalog").joinpath("schema.sql").read_text(encoding="utf-8"))
    for table, column, definition in _ADDED_COLUMNS:
        existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
        if column not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
    conn.commit()


def upsert_channel(
    conn,
    *,
    channel_id,
    handle,
    title,
    title_format,
    uploads_playlist_id,
    name=None,
    language=None,
    priority=3,
) -> None:
    conn.execute(
        """INSERT INTO channels (id, handle, title, title_format, uploads_playlist_id, name, language,
                                 priority)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(id) DO UPDATE SET handle=excluded.handle, title=excluded.title,
             title_format=excluded.title_format, uploads_playlist_id=excluded.uploads_playlist_id,
             name=excluded.name, language=excluded.language, priority=excluded.priority""",
        (channel_id, handle, title, title_format, uploads_playlist_id, name, language, priority),
    )


def get_or_create_song(conn, artist: str, title: str, key: str) -> int:
    row = conn.execute("SELECT id FROM songs WHERE normalized_key = ?", (key,)).fetchone()
    if row:
        return row["id"]
    cur = conn.execute(
        "INSERT INTO songs (artist, title, normalized_key) VALUES (?, ?, ?)", (artist, title, key)
    )
    return cur.lastrowid


def upsert_video(conn, *, video_id, channel_id, raw_title, published_at, duration_s, embeddable, song_id):
    conn.execute(
        """INSERT INTO videos (video_id, channel_id, raw_title, published_at, duration_s, embeddable,
                               song_id, fetched_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(video_id) DO UPDATE SET raw_title=excluded.raw_title,
             duration_s=excluded.duration_s, embeddable=excluded.embeddable,
             song_id=COALESCE(excluded.song_id, videos.song_id), fetched_at=excluded.fetched_at""",
        (
            video_id,
            channel_id,
            raw_title,
            published_at,
            duration_s,
            int(bool(embeddable)),
            song_id,
            now_iso(),
        ),
    )


def save_enrichment(conn, song_id: int, info: dict) -> None:
    conn.execute(
        """UPDATE songs SET mb_recording_id=?, mb_artist_id=?, release_year=?, artist_type=?,
             artist_gender=?, genres=?, enriched_at=? WHERE id=?""",
        (
            info.get("mb_recording_id"),
            info.get("mb_artist_id"),
            info.get("release_year"),
            info.get("artist_type"),
            info.get("artist_gender"),
            json.dumps(sorted(set(info.get("genres", [])))),
            now_iso(),
            song_id,
        ),
    )


def save_lyrics(conn, song_id: int, lines: list[tuple[int, str]], source: str | None) -> None:
    conn.execute("DELETE FROM lyric_lines WHERE song_id = ?", (song_id,))
    conn.executemany(
        "INSERT INTO lyric_lines (song_id, idx, start_ms, text) VALUES (?, ?, ?, ?)",
        [(song_id, i, ms, text) for i, (ms, text) in enumerate(lines)],
    )
    conn.execute(
        "UPDATE songs SET lyrics_source=?, lyrics_checked_at=? WHERE id=?", (source, now_iso(), song_id)
    )


def set_offset(conn, video_id: str, offset_ms: int) -> None:
    conn.execute(
        """INSERT INTO video_timing (video_id, offset_ms, calibrated_at) VALUES (?, ?, ?)
           ON CONFLICT(video_id) DO UPDATE SET offset_ms=excluded.offset_ms,
             calibrated_at=excluded.calibrated_at""",
        (video_id, offset_ms, now_iso()),
    )
