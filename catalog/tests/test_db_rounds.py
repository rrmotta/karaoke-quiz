import random

from catalog import db
from catalog.rounds import build_round


def make_db(calibrate=True):
    conn = db.connect(":memory:")
    db.init_db(conn)
    db.upsert_channel(
        conn, channel_id="UC1", handle="@k", title="K", title_format="artist_first", uploads_playlist_id="UU1"
    )
    sid = db.get_or_create_song(conn, "Nirvana", "Smells Like Teen Spirit", "nirvana|smells")
    assert db.get_or_create_song(conn, "Nirvana", "Smells Like Teen Spirit", "nirvana|smells") == sid
    db.upsert_video(
        conn,
        video_id="v1",
        channel_id="UC1",
        raw_title="t",
        published_at=None,
        duration_s=300,
        embeddable=True,
        song_id=sid,
    )
    db.save_lyrics(conn, sid, [(i * 4000, f"verso {i}") for i in range(10)], "lrclib")
    conn.execute("INSERT INTO song_categories VALUES (?, 'grunge')", (sid,))
    if calibrate:
        db.set_offset(conn, "v1", 1500)
    return conn


def test_round_has_consistent_timing():
    rnd = build_round(make_db(), "grunge", rng=random.Random(1))
    assert rnd["videoId"] == "v1"
    assert rnd["calibrated"] is True
    assert rnd["startSeconds"] < rnd["stopSeconds"] < rnd["answerEndSeconds"]
    assert len(rnd["leadIn"]) == 4 and len(rnd["answer"]) == 2
    # offset de 1,5 s aplicado: versos começam em múltiplos de 4 s
    assert (rnd["stopSeconds"] - 1.5) % 4 == 0


def test_uncalibrated_videos_are_skipped_by_default():
    conn = make_db(calibrate=False)
    assert build_round(conn, "grunge") is None
    rnd = build_round(conn, "grunge", allow_uncalibrated=True)
    assert rnd is not None and rnd["calibrated"] is False


def test_unknown_category():
    assert build_round(make_db(), "disney") is None


def test_init_db_upgrades_old_channels_table():
    conn = db.connect(":memory:")
    conn.execute(
        "CREATE TABLE channels (id TEXT PRIMARY KEY, handle TEXT UNIQUE, title TEXT, "
        "title_format TEXT NOT NULL DEFAULT 'artist_first', uploads_playlist_id TEXT, last_crawled_at TEXT)"
    )
    db.init_db(conn)
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(channels)")}
    assert {"name", "language", "priority"} <= cols
