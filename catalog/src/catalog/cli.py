"""Linha de comando do catalogador: `catalog <comando>`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from catalog import db
from catalog.categories import categorize, load_rules
from catalog.config import load_settings

DATA = Path("data")


def cmd_init_db(conn, args, settings):
    db.init_db(conn)
    print(f"Banco pronto em {settings.db_path}")


def cmd_crawl(conn, args, settings):
    from catalog.titles import parse_title
    from catalog.youtube import YouTubeClient

    yt = YouTubeClient(settings.youtube_api_key)
    channels = json.loads(Path(args.channels).read_text(encoding="utf-8"))
    for ch in channels:
        info = yt.channel_by_handle(ch["handle"])
        if not info:
            print(f"! canal não encontrado: {ch['handle']}", file=sys.stderr)
            continue
        fmt = ch.get("title_format", "artist_first")
        db.upsert_channel(
            conn,
            channel_id=info["id"],
            handle=ch["handle"],
            title=info["title"],
            title_format=fmt,
            uploads_playlist_id=info["uploads_playlist_id"],
        )
        ids = list(yt.playlist_video_ids(info["uploads_playlist_id"]))
        parsed_count = 0
        for video in yt.videos(ids):
            parsed = parse_title(video["title"], fmt)
            song_id = None
            if parsed:
                song_id = db.get_or_create_song(conn, parsed.artist, parsed.title, parsed.key)
                parsed_count += 1
            db.upsert_video(
                conn,
                video_id=video["video_id"],
                channel_id=info["id"],
                raw_title=video["title"],
                published_at=video["published_at"],
                duration_s=video["duration_s"],
                embeddable=video["embeddable"],
                song_id=song_id,
            )
        conn.execute("UPDATE channels SET last_crawled_at=? WHERE id=?", (db.now_iso(), info["id"]))
        conn.commit()
        print(f"{ch['handle']}: {len(ids)} vídeos, {parsed_count} identificados")
    print(f"Cota da API usada: {yt.quota_used} unidades")


def cmd_enrich(conn, args, settings):
    from catalog.enrich.musicbrainz import MusicBrainzClient

    mb = MusicBrainzClient(settings.mb_user_agent)
    rows = conn.execute(
        "SELECT id, artist, title FROM songs WHERE enriched_at IS NULL LIMIT ?", (args.limit,)
    ).fetchall()
    found = 0
    for row in rows:
        try:
            info = mb.lookup(row["artist"], row["title"])
        except Exception as exc:  # noqa: BLE001 - segue para a próxima música
            print(f"! {row['artist']} - {row['title']}: {exc}", file=sys.stderr)
            continue
        db.save_enrichment(conn, row["id"], info or {})
        found += bool(info)
        conn.commit()
    print(f"Enriquecidas: {found}/{len(rows)}")


def cmd_lyrics(conn, args, settings):
    from catalog.enrich.lrclib import LrclibClient

    client = LrclibClient(settings.mb_user_agent)
    rows = conn.execute(
        """SELECT s.id, s.artist, s.title,
                  (SELECT duration_s FROM videos v WHERE v.song_id = s.id LIMIT 1) AS duration_s
           FROM songs s WHERE s.lyrics_checked_at IS NULL LIMIT ?""",
        (args.limit,),
    ).fetchall()
    found = 0
    for row in rows:
        try:
            lines = client.synced_lyrics(row["artist"], row["title"])
        except Exception as exc:  # noqa: BLE001
            print(f"! {row['artist']} - {row['title']}: {exc}", file=sys.stderr)
            continue
        db.save_lyrics(conn, row["id"], lines, "lrclib" if lines else None)
        found += bool(lines)
        conn.commit()
    print(f"Letras sincronizadas: {found}/{len(rows)}")


def song_records(conn):
    for row in conn.execute("SELECT * FROM songs"):
        song = dict(row)
        song["genres"] = json.loads(song["genres"] or "[]")
        song["raw_titles"] = [
            r[0] for r in conn.execute("SELECT raw_title FROM videos WHERE song_id = ?", (song["id"],))
        ]
        yield song


def cmd_categorize(conn, args, settings):
    rules = load_rules(Path(args.rules))
    conn.execute("DELETE FROM song_categories")
    total = 0
    for song in song_records(conn):
        for cat in categorize(rules, song):
            conn.execute(
                "INSERT INTO song_categories (song_id, category_id) VALUES (?, ?)", (song["id"], cat)
            )
            total += 1
    conn.commit()
    print(f"{total} associações música→categoria")


def cmd_calibrate(conn, args, settings):
    db.set_offset(conn, args.video_id, args.offset_ms)
    conn.commit()
    print(f"{args.video_id}: offset {args.offset_ms} ms")


def cmd_stats(conn, args, settings):
    q = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print(f"Canais: {q('SELECT COUNT(*) FROM channels')}")
    print(
        f"Vídeos: {q('SELECT COUNT(*) FROM videos')} "
        f"(incorporáveis: {q('SELECT COUNT(*) FROM videos WHERE embeddable = 1')})"
    )
    print(
        f"Músicas: {q('SELECT COUNT(*) FROM songs')} "
        f"(com letra: {q('SELECT COUNT(DISTINCT song_id) FROM lyric_lines')})"
    )
    print(f"Vídeos calibrados: {q('SELECT COUNT(*) FROM video_timing')}")
    for row in conn.execute(
        "SELECT category_id, COUNT(*) n FROM song_categories GROUP BY category_id ORDER BY n DESC"
    ):
        print(f"  {row['category_id']}: {row['n']}")


def cmd_export_round(conn, args, settings):
    from catalog.rounds import build_round

    rnd = build_round(conn, args.category, allow_uncalibrated=args.allow_uncalibrated)
    if not rnd:
        sys.exit(f"Nenhuma música pronta na categoria '{args.category}'")
    out = json.dumps(rnd, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(out + "\n", encoding="utf-8")
        print(f"Rodada salva em {args.out}")
    else:
        print(out)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="catalog", description="Catalogador de instrumentais de karaokê")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db").set_defaults(func=cmd_init_db)
    s = sub.add_parser("crawl")
    s.add_argument("--channels", default=str(DATA / "channels.json"))
    s.set_defaults(func=cmd_crawl)
    for name, func in (("enrich", cmd_enrich), ("lyrics", cmd_lyrics)):
        s = sub.add_parser(name)
        s.add_argument("--limit", type=int, default=500)
        s.set_defaults(func=func)
    s = sub.add_parser("categorize")
    s.add_argument("--rules", default=str(DATA / "categories.json"))
    s.set_defaults(func=cmd_categorize)
    s = sub.add_parser("calibrate")
    s.add_argument("video_id")
    s.add_argument("offset_ms", type=int)
    s.set_defaults(func=cmd_calibrate)
    sub.add_parser("stats").set_defaults(func=cmd_stats)
    s = sub.add_parser("export-round")
    s.add_argument("--category", required=True)
    s.add_argument("--out")
    s.add_argument("--allow-uncalibrated", action="store_true")
    s.set_defaults(func=cmd_export_round)
    return p


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    settings = load_settings()
    conn = db.connect(settings.db_path)
    try:
        if args.command != "init-db":
            db.init_db(conn)  # idempotente
        args.func(conn, args, settings)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
