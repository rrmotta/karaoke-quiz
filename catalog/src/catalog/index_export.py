"""Exporta o catálogo para os arquivos estáticos que o jogo lê (game/data/).

index.json traz músicas, categorias e vídeos tocáveis; as letras ficam em lyrics/<song_id>.json
para o índice continuar leve. Só entram vídeos que permitem incorporação.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from catalog.db import now_iso


def build_index(conn: sqlite3.Connection, category_names: dict[str, str] | None = None) -> dict:
    category_names = category_names or {}
    channels = [
        {
            "id": r["id"],
            "name": r["name"] or r["title"],
            "language": r["language"],
            "priority": r["priority"],
        }
        for r in conn.execute("SELECT * FROM channels ORDER BY priority, COALESCE(name, title)")
    ]
    cats_by_song: dict[int, list[str]] = {}
    for r in conn.execute("SELECT song_id, category_id FROM song_categories ORDER BY category_id"):
        cats_by_song.setdefault(r["song_id"], []).append(r["category_id"])
    with_lyrics = {r[0] for r in conn.execute("SELECT DISTINCT song_id FROM lyric_lines")}

    videos_by_song: dict[int, list[dict]] = {}
    for r in conn.execute(
        """SELECT v.song_id, v.video_id, v.channel_id, v.duration_s, t.offset_ms, c.priority
           FROM videos v
           JOIN channels c ON c.id = v.channel_id
           LEFT JOIN video_timing t ON t.video_id = v.video_id
           WHERE v.embeddable = 1 AND v.song_id IS NOT NULL
           ORDER BY (t.offset_ms IS NULL), c.priority, v.published_at DESC"""
    ):
        videos_by_song.setdefault(r["song_id"], []).append(
            {
                "videoId": r["video_id"],
                "channelId": r["channel_id"],
                "durationS": r["duration_s"],
                "offsetMs": r["offset_ms"],
            }
        )

    songs = []
    for r in conn.execute("SELECT id, artist, title, release_year FROM songs ORDER BY artist, title"):
        videos = videos_by_song.get(r["id"])
        if not videos:
            continue
        songs.append(
            {
                "id": r["id"],
                "artist": r["artist"],
                "title": r["title"],
                "year": r["release_year"],
                "categories": cats_by_song.get(r["id"], []),
                "hasLyrics": r["id"] in with_lyrics,
                "videos": videos,
            }
        )

    used = sorted({c for s in songs for c in s["categories"]})
    return {
        "version": 1,
        "generatedAt": now_iso(),
        "channels": channels,
        "categories": [{"id": c, "name": category_names.get(c, c)} for c in used],
        "songs": songs,
    }


def export(conn: sqlite3.Connection, out_dir: Path, category_names: dict[str, str] | None = None) -> dict:
    out_dir = Path(out_dir)
    lyrics_dir = out_dir / "lyrics"
    lyrics_dir.mkdir(parents=True, exist_ok=True)
    index = build_index(conn, category_names)
    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False) + "\n", encoding="utf-8")

    wanted = {s["id"] for s in index["songs"] if s["hasLyrics"]}
    for old in lyrics_dir.glob("*.json"):
        if old.stem.isdigit() and int(old.stem) not in wanted:
            old.unlink()
    for song_id in wanted:
        lines = conn.execute(
            "SELECT start_ms, text FROM lyric_lines WHERE song_id = ? ORDER BY idx", (song_id,)
        ).fetchall()
        (lyrics_dir / f"{song_id}.json").write_text(
            json.dumps([[r["start_ms"], r["text"]] for r in lines], ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    return index
