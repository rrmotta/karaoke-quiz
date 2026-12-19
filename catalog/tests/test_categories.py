import json
from pathlib import Path

from catalog.categories import categorize

RULES = json.loads((Path(__file__).parents[1] / "data" / "categories.json").read_text(encoding="utf-8"))


def song(**kw):
    base = {"artist_type": None, "artist_gender": None, "release_year": None, "genres": [], "raw_titles": []}
    base.update(kw)
    return base


def test_diva_2000s():
    s = song(artist_type="Person", artist_gender="Female", release_year=2004, genres=["pop"])
    assert "divas-2000s" in categorize(RULES, s)


def test_diva_wrong_decade():
    s = song(artist_type="Person", artist_gender="Female", release_year=2012, genres=["pop"])
    assert "divas-2000s" not in categorize(RULES, s)


def test_grunge():
    assert categorize(RULES, song(genres=["Grunge", "rock"], release_year=1991)) == ["grunge"]


def test_disney_by_title_keyword():
    s = song(raw_titles=["Let It Go (From Disney's Frozen) - Karaoke"])
    assert "disney" in categorize(RULES, s)


def test_song_without_data_has_no_category():
    assert categorize(RULES, song()) == []
