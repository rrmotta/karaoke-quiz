"""Extrai artista e música do título de um vídeo de karaokê."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Trechos que indicam a versão karaokê/instrumental e não fazem parte do nome da música.
_NOISE = re.compile(
    r"""
    [\(\[][^\)\]]*(karaok[eê]|instrumental|lyrics?|letra|backing\s*track|sing\s*along|
                   no\s*vocals?|sem\s*voz|playback|official|oficial|\bhd\b|\b4k\b|version|vers[aã]o)
    [^\)\]]*[\)\]]
    |\b(karaok[eê]\s*version|karaok[eê]|instrumental|with\s+lyrics|com\s+letra|playback)\b
    """,
    re.IGNORECASE | re.VERBOSE,
)
_SEPARATORS = re.compile(r"\s+[-–—|]\s+|\s*[|]\s*")
_SPACES = re.compile(r"\s+")


@dataclass(frozen=True)
class ParsedTitle:
    artist: str
    title: str

    @property
    def key(self) -> str:
        return f"{normalize(self.artist)}|{normalize(self.title)}"


def normalize(text: str) -> str:
    """Minúsculas, sem acento, sem pontuação e sem 'feat.' para comparar nomes."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"\b(feat\.?|ft\.?|featuring)\b.*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"[^a-z0-9 ]+", " ", text.lower())
    return _SPACES.sub(" ", text).strip()


def _clean(part: str) -> str:
    return _SPACES.sub(" ", part).strip(" -–—|\"'“”")


def parse_title(raw: str, title_format: str = "artist_first") -> ParsedTitle | None:
    """Retorna (artista, música) ou None se o título não tiver o formato esperado.

    title_format:
        artist_first -> "Artista - Música (Karaoke Version)"
        song_first   -> "Música - Artista | Karaoke Version | Canal"
    """
    stripped = _NOISE.sub(" ", raw)
    parts = [_clean(p) for p in _SEPARATORS.split(stripped)]
    parts = [p for p in parts if p]
    if len(parts) < 2:
        return None
    first, second = parts[0], parts[1]
    if title_format == "song_first":
        artist, title = second, first
    elif title_format == "artist_first":
        artist, title = first, second
    else:
        raise ValueError(f"title_format desconhecido: {title_format}")
    if not artist or not title:
        return None
    return ParsedTitle(artist=artist, title=title)
