"""Letras sincronizadas via LRCLIB (https://lrclib.net)."""

from __future__ import annotations

import re

import httpx

API = "https://lrclib.net/api"
_LRC_LINE = re.compile(r"^\[(\d+):(\d{2})(?:[.:](\d{1,3}))?\](.*)$")


def parse_lrc(lrc: str) -> list[tuple[int, str]]:
    """Converte LRC em [(início_ms, texto)], ignorando linhas vazias e metadados."""
    lines: list[tuple[int, str]] = []
    for raw in lrc.splitlines():
        m = _LRC_LINE.match(raw.strip())
        if not m:
            continue
        minutes, seconds, frac, text = m.groups()
        text = text.strip()
        if not text:
            continue
        ms = int(frac.ljust(3, "0")) if frac else 0
        lines.append(((int(minutes) * 60 + int(seconds)) * 1000 + ms, text))
    lines.sort(key=lambda x: x[0])
    return lines


class LrclibClient:
    def __init__(self, user_agent: str, client: httpx.Client | None = None):
        self.http = client or httpx.Client(timeout=30, headers={"User-Agent": user_agent})

    def synced_lyrics(self, artist: str, title: str, duration_s: int | None = None) -> list[tuple[int, str]]:
        params: dict = {"artist_name": artist, "track_name": title}
        if duration_s:
            params["duration"] = duration_s
        resp = self.http.get(f"{API}/get", params=params)
        if resp.status_code == 404:
            return []
        resp.raise_for_status()
        return parse_lrc(resp.json().get("syncedLyrics") or "")
