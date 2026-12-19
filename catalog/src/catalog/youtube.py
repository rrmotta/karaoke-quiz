"""Cliente mínimo da YouTube Data API v3. Só lê metadados; nunca baixa mídia."""

from __future__ import annotations

import re
from collections.abc import Iterator

import httpx

API = "https://www.googleapis.com/youtube/v3"
_DURATION = re.compile(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")


def parse_duration(iso: str) -> int | None:
    """Converte duração ISO 8601 (ex.: PT4M13S) em segundos."""
    m = _DURATION.match(iso or "")
    if not m or not any(m.groups()):
        return None
    d, h, mi, s = (int(x) if x else 0 for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


class YouTubeClient:
    def __init__(self, api_key: str, client: httpx.Client | None = None):
        if not api_key:
            raise ValueError("YOUTUBE_API_KEY não definida (veja .env.example)")
        self.api_key = api_key
        self.http = client or httpx.Client(timeout=30)
        self.quota_used = 0

    def _get(self, path: str, cost: int = 1, **params) -> dict:
        params["key"] = self.api_key
        resp = self.http.get(f"{API}/{path}", params=params)
        resp.raise_for_status()
        self.quota_used += cost
        return resp.json()

    def channel_by_handle(self, handle: str) -> dict | None:
        """Retorna {id, title, uploads_playlist_id} do canal."""
        data = self._get("channels", part="snippet,contentDetails", forHandle=handle)
        items = data.get("items") or []
        if not items:
            return None
        item = items[0]
        return {
            "id": item["id"],
            "title": item["snippet"]["title"],
            "uploads_playlist_id": item["contentDetails"]["relatedPlaylists"]["uploads"],
        }

    def playlist_video_ids(self, playlist_id: str) -> Iterator[str]:
        token = None
        while True:
            params = {"part": "contentDetails", "playlistId": playlist_id, "maxResults": 50}
            if token:
                params["pageToken"] = token
            data = self._get("playlistItems", **params)
            for item in data.get("items", []):
                yield item["contentDetails"]["videoId"]
            token = data.get("nextPageToken")
            if not token:
                return

    def videos(self, video_ids: list[str]) -> Iterator[dict]:
        """Detalhes em lotes de 50: título, data, duração e se permite incorporação."""
        for i in range(0, len(video_ids), 50):
            batch = video_ids[i : i + 50]
            data = self._get("videos", part="snippet,contentDetails,status", id=",".join(batch))
            for item in data.get("items", []):
                yield {
                    "video_id": item["id"],
                    "title": item["snippet"]["title"],
                    "published_at": item["snippet"].get("publishedAt"),
                    "duration_s": parse_duration(item["contentDetails"].get("duration", "")),
                    "embeddable": bool(item.get("status", {}).get("embeddable", False)),
                }
