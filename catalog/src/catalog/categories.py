"""Classificação de músicas em categorias por regras declarativas (data/categories.json).

Condições suportadas em "match":
    artist_type, artist_gender  -> lista de valores aceitos (MusicBrainz)
    year_min, year_max          -> faixa de ano de lançamento
    genres_any                  -> pelo menos um gênero/tag em comum
    title_keywords_any          -> palavra no título bruto de algum vídeo da música
"match_mode": "all" (padrão) exige todas as condições; "any" basta uma.
"""

from __future__ import annotations

import json
from pathlib import Path


def load_rules(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def _checks(match: dict, song: dict) -> list[bool]:
    results = []
    if "artist_type" in match:
        results.append(song.get("artist_type") in match["artist_type"])
    if "artist_gender" in match:
        results.append(song.get("artist_gender") in match["artist_gender"])
    year = song.get("release_year")
    if "year_min" in match:
        results.append(year is not None and year >= match["year_min"])
    if "year_max" in match:
        results.append(year is not None and year <= match["year_max"])
    if "genres_any" in match:
        genres = {g.lower() for g in song.get("genres", [])}
        results.append(bool(genres & {g.lower() for g in match["genres_any"]}))
    if "title_keywords_any" in match:
        titles = " ".join(song.get("raw_titles", [])).lower()
        results.append(any(k.lower() in titles for k in match["title_keywords_any"]))
    return results


def matches(rule: dict, song: dict) -> bool:
    results = _checks(rule.get("match", {}), song)
    if not results:
        return False
    return any(results) if rule.get("match_mode") == "any" else all(results)


def categorize(rules: list[dict], song: dict) -> list[str]:
    return [r["id"] for r in rules if matches(r, song)]
