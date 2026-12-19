"""Monta uma rodada de "continue a música" a partir do catálogo."""

from __future__ import annotations

import random
import sqlite3


def build_round(
    conn: sqlite3.Connection,
    category: str,
    *,
    rng: random.Random | None = None,
    lead_in_lines: int = 4,
    answer_lines: int = 2,
    allow_uncalibrated: bool = False,
) -> dict | None:
    """Sorteia música da categoria com letra e vídeo incorporável.

    O vídeo toca a partir de `lead_in_lines` versos antes do ponto de parada e pausa no início
    do verso que o jogador precisa cantar. Tempos em segundos, já ajustados pelo offset do vídeo.
    """
    rng = rng or random.Random()
    timing_join = "LEFT JOIN" if allow_uncalibrated else "JOIN"
    candidates = conn.execute(
        f"""SELECT s.id AS song_id, s.artist, s.title, v.video_id, v.duration_s,
                   COALESCE(t.offset_ms, 0) AS offset_ms,
                   t.video_id IS NOT NULL AS calibrated
            FROM songs s
            JOIN song_categories c ON c.song_id = s.id AND c.category_id = ?
            JOIN videos v ON v.song_id = s.id AND v.embeddable = 1
            {timing_join} video_timing t ON t.video_id = v.video_id
            WHERE EXISTS (SELECT 1 FROM lyric_lines l WHERE l.song_id = s.id)""",
        (category,),
    ).fetchall()
    rng.shuffle(candidates)

    for cand in candidates:
        lines = conn.execute(
            "SELECT start_ms, text FROM lyric_lines WHERE song_id = ? ORDER BY idx", (cand["song_id"],)
        ).fetchall()
        # Precisa de introdução + resposta + um verso seguinte (para saber onde a resposta termina).
        first_stop = lead_in_lines
        last_stop = len(lines) - answer_lines - 1
        if last_stop < first_stop:
            continue
        stop = rng.randint(first_stop, last_stop)
        off = cand["offset_ms"]

        def sec(ms: int, off: int = off) -> float:
            return round(max(0, ms + off) / 1000, 2)

        return {
            "category": category,
            "artist": cand["artist"],
            "title": cand["title"],
            "videoId": cand["video_id"],
            "startSeconds": sec(lines[stop - lead_in_lines]["start_ms"]),
            "stopSeconds": sec(lines[stop]["start_ms"]),
            "answerEndSeconds": sec(lines[stop + answer_lines]["start_ms"]),
            "leadIn": [r["text"] for r in lines[stop - lead_in_lines : stop]],
            "answer": [r["text"] for r in lines[stop : stop + answer_lines]],
            "calibrated": bool(cand["calibrated"]),
        }
    return None
