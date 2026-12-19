import pytest

from catalog.titles import normalize, parse_title


@pytest.mark.parametrize(
    "raw, fmt, artist, title",
    [
        ("Adele - Hello (Karaoke Version)", "artist_first", "Adele", "Hello"),
        (
            "Nirvana - Smells Like Teen Spirit [Karaoke Instrumental]",
            "artist_first",
            "Nirvana",
            "Smells Like Teen Spirit",
        ),
        ("Hello - Adele | Karaoke Version | KaraFun", "song_first", "Adele", "Hello"),
        ("Beyoncé – Halo (Instrumental with Lyrics)", "artist_first", "Beyoncé", "Halo"),
        (
            "Tim Maia - Gostava Tanto de Você (Karaokê com letra)",
            "artist_first",
            "Tim Maia",
            "Gostava Tanto de Você",
        ),
    ],
)
def test_parse_title(raw, fmt, artist, title):
    parsed = parse_title(raw, fmt)
    assert parsed is not None
    assert (parsed.artist, parsed.title) == (artist, title)


def test_parse_title_without_separator_returns_none():
    assert parse_title("Karaoke night compilation") is None


def test_unknown_format_raises():
    with pytest.raises(ValueError):
        parse_title("A - B", "weird")


def test_normalize_removes_accents_and_feat():
    assert normalize("Beyoncé feat. Jay-Z") == "beyonce"
    assert normalize("  Don't  Stop!  ") == "don t stop"


def test_key_is_stable_across_formats():
    a = parse_title("Adele - Hello (Karaoke Version)", "artist_first")
    b = parse_title("Hello - Adele | Karaoke Version | KaraFun", "song_first")
    assert a.key == b.key
