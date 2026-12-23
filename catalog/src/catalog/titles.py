"""Extrai artista e música do título de um vídeo de karaokê."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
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


def split_title(raw: str) -> tuple[str, str] | None:
    """Remove marcações de karaokê e devolve as duas primeiras partes do título."""
    stripped = _NOISE.sub(" ", raw)
    parts = [p for p in (_clean(p) for p in _SEPARATORS.split(stripped)) if p]
    if len(parts) < 2:
        return None
    return parts[0], parts[1]


def parse_title(raw: str, title_format: str = "artist_first") -> ParsedTitle | None:
    """Retorna (artista, música) ou None se o título não tiver o formato esperado.

    title_format:
        artist_first -> "Artista - Música (Karaoke Version)"
        song_first   -> "Música - Artista | Karaoke Version | Canal"
    Para canais com formato misto ou desconhecido, use TitleResolver com "auto".
    """
    if title_format not in ("artist_first", "song_first"):
        raise ValueError(f"title_format desconhecido: {title_format}")
    parts = split_title(raw)
    if not parts:
        return None
    first, second = parts
    if title_format == "song_first":
        first, second = second, first
    return ParsedTitle(artist=first, title=second)


class TitleResolver:
    """Decide a ordem artista/música olhando o canal inteiro.

    Artistas se repetem entre os vídeos de um canal; nomes de música quase nunca. Em cada título,
    a parte que mais aparece no resto do canal é o artista. Empates usam a ordem predominante do
    canal ("auto") ou a ordem configurada.
    """

    def __init__(self, titles: list[str], title_format: str = "auto"):
        if title_format not in ("auto", "artist_first", "song_first"):
            raise ValueError(f"title_format desconhecido: {title_format}")
        self.title_format = title_format
        self.freq: Counter[str] = Counter()
        split = [p for p in (split_title(t) for t in titles) if p]
        for a, b in split:
            self.freq[normalize(a)] += 1
            self.freq[normalize(b)] += 1
        votes = Counter(self._vote(a, b) for a, b in split)
        votes.pop(None, None)
        self.default = (
            title_format
            if title_format != "auto"
            else ("song_first" if votes["song_first"] > votes["artist_first"] else "artist_first")
        )

    def _vote(self, a: str, b: str) -> str | None:
        fa, fb = self.freq[normalize(a)], self.freq[normalize(b)]
        if fa > fb:
            return "artist_first"
        if fb > fa:
            return "song_first"
        return None

    def parse(self, raw: str) -> ParsedTitle | None:
        parts = split_title(raw)
        if not parts:
            return None
        order = self.default
        if self.title_format == "auto":
            order = self._vote(*parts) or self.default
        return parse_title(raw, order)
