from catalog.enrich.lrclib import parse_lrc
from catalog.enrich.musicbrainz import build_info, pick_recording


def test_parse_lrc():
    lrc = "[ar:Adele]\n[00:01.50] Hello, it's me\n[00:05.123]I was wondering\n[00:09.00]\n[01:02]Fim"
    assert parse_lrc(lrc) == [(1500, "Hello, it's me"), (5123, "I was wondering"), (62000, "Fim")]


def test_pick_recording_prefers_earliest_matching():
    recs = [
        {
            "id": "late",
            "title": "Hello",
            "first-release-date": "2016",
            "artist-credit": [{"name": "Adele", "artist": {"id": "x", "name": "Adele"}}],
        },
        {
            "id": "cover",
            "title": "Hello",
            "first-release-date": "2014",
            "artist-credit": [{"name": "Someone", "artist": {"id": "y", "name": "Someone"}}],
        },
        {
            "id": "orig",
            "title": "Hello",
            "first-release-date": "2015-10-23",
            "artist-credit": [{"name": "Adele", "artist": {"id": "x", "name": "Adele"}}],
        },
    ]
    assert pick_recording(recs, "Adele", "Hello")["id"] == "orig"
    assert pick_recording(recs, "Nobody", "Hello") is None


def test_build_info():
    info = build_info(
        {"id": "r1", "first-release-date": "2003-05-01"},
        {
            "id": "a1",
            "type": "Person",
            "gender": "Female",
            "genres": [{"name": "Pop"}],
            "tags": [{"name": "R&B", "count": 2}, {"name": "x", "count": 0}],
        },
    )
    assert info["release_year"] == 2003
    assert info["genres"] == ["pop", "r&b"]
    assert info["artist_gender"] == "Female"
