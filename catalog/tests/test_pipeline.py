"""Fluxo completo com a API do YouTube simulada: crawl -> categorize -> export-index."""

import json
from types import SimpleNamespace

import httpx

from catalog import cli, db

CHANNELS = [
    {
        "id": "UC" + "a" * 22,
        "name": "Canal A",
        "title_format": "artist_first",
        "priority": 1,
        "language": "en",
    },
    {"id": "UC" + "b" * 22, "name": "Canal B", "title_format": "auto", "priority": 2, "language": "en"},
]
VIDEOS = {
    "UU" + "a" * 22: [
        ("va1", "Nirvana - Come As You Are (Karaoke Version)", True),
        ("va2", "Nirvana - Lithium (Karaoke Version)", True),
        ("va3", "Live stream", True),
    ],
    "UU" + "b" * 22: [
        ("vb1", "Lithium - Nirvana | Karaoke Version", True),
        ("vb2", "Heart-Shaped Box - Nirvana | Karaoke Version", False),
        ("vb3", "Black - Pearl Jam | Karaoke Version", True),
        ("vb4", "Alive - Pearl Jam | Karaoke Version", True),
    ],
}


def fake_youtube(request: httpx.Request) -> httpx.Response:
    path, params = request.url.path.rsplit("/", 1)[-1], request.url.params
    if path == "channels":
        items = [
            {
                "id": cid,
                "snippet": {"title": cid},
                "statistics": {},
                "contentDetails": {"relatedPlaylists": {"uploads": "UU" + cid[2:]}},
            }
            for cid in params["id"].split(",")
        ]
        return httpx.Response(200, json={"items": items})
    if path == "playlistItems":
        vids = VIDEOS[params["playlistId"]]
        return httpx.Response(200, json={"items": [{"contentDetails": {"videoId": v[0]}} for v in vids]})
    if path == "videos":
        info = {v[0]: v for vids in VIDEOS.values() for v in vids}
        items = [
            {
                "id": i,
                "snippet": {"title": info[i][1], "publishedAt": "2020-01-01T00:00:00Z"},
                "contentDetails": {"duration": "PT4M"},
                "status": {"embeddable": info[i][2]},
            }
            for i in params["id"].split(",")
        ]
        return httpx.Response(200, json={"items": items})
    raise AssertionError(path)


def test_crawl_categorize_and_export(tmp_path, monkeypatch):
    from catalog import youtube

    real_init = youtube.YouTubeClient.__init__

    def init(self, api_key, client=None):
        real_init(self, api_key, httpx.Client(transport=httpx.MockTransport(fake_youtube)))

    monkeypatch.setattr(youtube.YouTubeClient, "__init__", init)
    channels_file = tmp_path / "channels.json"
    channels_file.write_text(json.dumps(CHANNELS), encoding="utf-8")
    rules = tmp_path / "rules.json"
    rules.write_text(json.dumps([{"id": "grunge", "name": "Grunge", "match": {"genres_any": ["grunge"]}}]))

    conn = db.connect(":memory:")
    db.init_db(conn)
    settings = SimpleNamespace(youtube_api_key="k")
    cli.cmd_crawl(conn, SimpleNamespace(channels=str(channels_file), channel=None, max_videos=None), settings)

    songs = {r["normalized_key"]: r["id"] for r in conn.execute("SELECT * FROM songs")}
    assert set(songs) == {
        "nirvana|come as you are",
        "nirvana|lithium",
        "nirvana|heart shaped box",
        "pearl jam|black",
        "pearl jam|alive",
    }
    # mesma música em dois canais vira uma música só, com dois vídeos
    lithium = songs["nirvana|lithium"]
    assert conn.execute("SELECT COUNT(*) FROM videos WHERE song_id=?", (lithium,)).fetchone()[0] == 2

    for key in ("nirvana|lithium", "pearl jam|black"):
        db.save_enrichment(conn, songs[key], {"genres": ["grunge"]})
    db.save_lyrics(conn, lithium, [(1000, "verso")], "lrclib")
    db.set_offset(conn, "vb1", 500)
    cli.cmd_categorize(conn, SimpleNamespace(rules=str(rules)), settings)

    out = tmp_path / "game-data"
    cli.cmd_export_index(conn, SimpleNamespace(out=str(out), rules=str(rules)), settings)
    index = json.loads((out / "index.json").read_text(encoding="utf-8"))

    by_title = {s["title"]: s for s in index["songs"]}
    assert "Heart-Shaped Box" not in by_title  # único vídeo não permite incorporação
    assert index["categories"] == [{"id": "grunge", "name": "Grunge"}]
    lith = by_title["Lithium"]
    assert lith["categories"] == ["grunge"] and lith["hasLyrics"]
    # vídeo calibrado vem primeiro, mesmo sendo de canal com prioridade menor
    assert [v["videoId"] for v in lith["videos"]] == ["vb1", "va2"]
    assert lith["videos"][0]["offsetMs"] == 500
    assert json.loads((out / "lyrics" / f"{lithium}.json").read_text()) == [[1000, "verso"]]

    # calibrações vindas da página de calibração
    cal = tmp_path / "cal.json"
    cal.write_text(json.dumps([{"videoId": "va2", "offsetMs": -250}, {"videoId": "nope", "offsetMs": 1}]))
    cli.cmd_import_calibrations(conn, SimpleNamespace(file=str(cal)), settings)
    assert conn.execute("SELECT offset_ms FROM video_timing WHERE video_id='va2'").fetchone()[0] == -250
