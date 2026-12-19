"""Enriquecimento via MusicBrainz (dados CC0). Limite: 1 requisição por segundo."""

from __future__ import annotations

import time

import httpx

from catalog.titles import normalize

API = "https://musicbrainz.org/ws/2"


def _quote(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


class MusicBrainzClient:
    def __init__(self, user_agent: str, client: httpx.Client | None = None, min_interval: float = 1.1):
        self.http = client or httpx.Client(timeout=30, headers={"User-Agent": user_agent})
        self.min_interval = min_interval
        self._last = 0.0

    def _get(self, path: str, **params) -> dict:
        wait = self.min_interval - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        params["fmt"] = "json"
        resp = self.http.get(f"{API}/{path}", params=params)
        self._last = time.monotonic()
        resp.raise_for_status()
        return resp.json()

    def lookup(self, artist: str, title: str) -> dict | None:
        query = f'artist:"{_quote(artist)}" AND recording:"{_quote(title)}"'
        data = self._get("recording", query=query, limit=10)
        recording = pick_recording(data.get("recordings", []), artist, title)
        if not recording:
            return None
        credit = recording["artist-credit"][0]["artist"]
        artist_data = self._get(f"artist/{credit['id']}", inc="genres+tags")
        return build_info(recording, artist_data)


def pick_recording(recordings: list[dict], artist: str, title: str) -> dict | None:
    """Escolhe a gravação mais antiga cujo artista e título batem com o esperado."""
    want_artist, want_title = normalize(artist), normalize(title)
    matches = []
    for rec in recordings:
        credits = rec.get("artist-credit") or []
        if not credits:
            continue
        if normalize(rec.get("title", "")) != want_title:
            continue
        if (
            normalize(credits[0].get("name", "")) != want_artist
            and normalize(credits[0].get("artist", {}).get("name", "")) != want_artist
        ):
            continue
        matches.append(rec)
    if not matches:
        return None
    return min(matches, key=lambda r: r.get("first-release-date") or "9999")


def build_info(recording: dict, artist_data: dict) -> dict:
    year = None
    date = recording.get("first-release-date") or ""
    if len(date) >= 4 and date[:4].isdigit():
        year = int(date[:4])
    genres = {g["name"].lower() for g in artist_data.get("genres", [])}
    genres |= {t["name"].lower() for t in artist_data.get("tags", []) if t.get("count", 0) > 0}
    return {
        "mb_recording_id": recording["id"],
        "mb_artist_id": artist_data.get("id"),
        "release_year": year,
        "artist_type": artist_data.get("type"),
        "artist_gender": artist_data.get("gender"),
        "genres": sorted(genres),
    }
