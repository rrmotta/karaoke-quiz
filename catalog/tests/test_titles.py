import pytest

from catalog.titles import TitleResolver, normalize, parse_title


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


def test_resolver_detects_song_first_channel():
    titles = [
        "Hello - Adele | Karaoke Version | KaraFun",
        "Skyfall - Adele | Karaoke Version | KaraFun",
        "Halo - Beyoncé | Karaoke Version | KaraFun",
        "Crazy in Love - Beyoncé | Karaoke Version | KaraFun",
        "Lose Yourself - Eminem | Karaoke Version | KaraFun",
    ]
    r = TitleResolver(titles, "auto")
    assert r.default == "song_first"
    # Artista que aparece uma vez só segue a ordem predominante do canal.
    p = r.parse("Lose Yourself - Eminem | Karaoke Version | KaraFun")
    assert (p.artist, p.title) == ("Eminem", "Lose Yourself")


def test_resolver_handles_mixed_order_titles():
    titles = [
        "Amado Batista - Folha Seca - Karaokê",
        "Amado Batista - Princesa - Karaokê",
        "Secretária - Amado Batista - Karaokê",
        "Karametade - Morango do Nordeste - Karaokê",
        "Karametade - Lua - Karaokê",
    ]
    r = TitleResolver(titles, "auto")
    mixed = r.parse("Secretária - Amado Batista - Karaokê")
    assert (mixed.artist, mixed.title) == ("Amado Batista", "Secretária")
    assert r.parse("Karametade - Lua - Karaokê").artist == "Karametade"


def test_resolver_fixed_format_ignores_frequency():
    r = TitleResolver(["A - X", "B - X"], "artist_first")
    assert r.parse("A - X").artist == "A"
