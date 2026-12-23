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


def _resolve_channels(yt, channels: list[dict]) -> list[tuple[dict, dict | None]]:
    """Casa cada canal configurado com os dados oficiais da API (por id; senão por handle)."""
    by_id = yt.channels_by_ids([c["id"] for c in channels if c.get("id")])
    resolved = []
    for ch in channels:
        info = by_id.get(ch["id"]) if ch.get("id") else yt.channel_by_handle(ch["handle"])
        resolved.append((ch, info))
    return resolved


def _selected(channels: list[dict], wanted: list[str] | None) -> list[dict]:
    if not wanted:
        return channels
    keys = {w.lower() for w in wanted}
    return [
        c
        for c in channels
        if {(c.get("id") or "").lower(), (c.get("handle") or "").lower(), (c.get("name") or "").lower()}
        & keys
    ]


def cmd_channels_check(conn, args, settings):
    from catalog.channels import load_channels
    from catalog.youtube import YouTubeClient

    yt = YouTubeClient(settings.youtube_api_key)
    channels = load_channels(Path(args.channels))
    missing = 0
    for ch, info in _resolve_channels(yt, channels):
        label = ch.get("name") or ch.get("handle") or ch["id"]
        if not info:
            missing += 1
            print(f"✗ {label}: não encontrado ({ch.get('id') or ch.get('handle')})")
            continue
        subs = f"{info['subscribers']:,}".replace(",", ".") if info["subscribers"] is not None else "?"
        print(
            f'✓ {label}: "{info["title"]}" {info["handle"] or ""} · {subs} inscritos · '
            f"{info['video_count']} vídeos · id {info['id']}"
        )
    print(f"{len(channels) - missing}/{len(channels)} canais confirmados · cota usada: {yt.quota_used}")
    if missing:
        sys.exit(1)


def cmd_crawl(conn, args, settings):
    from catalog.channels import load_channels
    from catalog.titles import TitleResolver
    from catalog.youtube import YouTubeClient

    yt = YouTubeClient(settings.youtube_api_key)
    channels = _selected(load_channels(Path(args.channels)), args.channel)
    for ch, info in _resolve_channels(yt, channels):
        label = ch.get("name") or ch.get("handle") or ch.get("id")
        if not info:
            print(f"! canal não encontrado: {label}", file=sys.stderr)
            continue
        db.upsert_channel(
            conn,
            channel_id=info["id"],
            handle=ch.get("handle") or info["handle"],
            title=info["title"],
            title_format=ch["title_format"],
            uploads_playlist_id=info["uploads_playlist_id"],
            name=ch.get("name"),
            language=ch.get("language"),
            priority=ch["priority"],
        )
        ids = list(yt.playlist_video_ids(info["uploads_playlist_id"]))
        if args.max_videos:
            ids = ids[: args.max_videos]
        videos = list(yt.videos(ids))
        resolver = TitleResolver([v["title"] for v in videos], ch["title_format"])
        parsed_count = 0
        for video in videos:
            parsed = resolver.parse(video["title"])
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
        order = resolver.default.replace("_", " ")
        print(f"{label}: {len(videos)} vídeos, {parsed_count} identificados (ordem predominante: {order})")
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


def cmd_export_index(conn, args, settings):
    from catalog.index_export import export

    names = {r["id"]: r["name"] for r in load_rules(Path(args.rules))}
    index = export(conn, Path(args.out), names)
    playable = sum(1 for s in index["songs"] if s["hasLyrics"])
    print(
        f"Índice em {args.out}: {len(index['songs'])} músicas tocáveis "
        f"({playable} com letra sincronizada), {len(index['channels'])} canais"
    )


def cmd_import_calibrations(conn, args, settings):
    """Importa o JSON baixado da página game/calibrate.html: [{"videoId": ..., "offsetMs": ...}]."""
    items = json.loads(Path(args.file).read_text(encoding="utf-8"))
    known = {r[0] for r in conn.execute("SELECT video_id FROM videos")}
    done = 0
    for item in items:
        vid, off = item.get("videoId"), item.get("offsetMs")
        if vid not in known or not isinstance(off, int):
            print(f"! ignorado: {item}", file=sys.stderr)
            continue
        db.set_offset(conn, vid, off)
        done += 1
    conn.commit()
    print(f"{done} calibrações importadas")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="catalog", description="Catalogador de instrumentais de karaokê")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db").set_defaults(func=cmd_init_db)
    s = sub.add_parser("crawl")
    s.add_argument("--channels", default=str(DATA / "channels.json"))
    s.add_argument("--channel", action="append", help="só este canal (id, @handle ou nome); repetível")
    s.add_argument("--max-videos", type=int, help="limita vídeos por canal (para testes)")
    s.set_defaults(func=cmd_crawl)
    s = sub.add_parser("channels", help="confere os canais de data/channels.json na API")
    s.add_argument("action", choices=["check"])
    s.add_argument("--channels", default=str(DATA / "channels.json"))
    s.set_defaults(func=cmd_channels_check)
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
    s = sub.add_parser("export-index", help="gera game/data/ para a busca do jogo")
    s.add_argument("--out", default="../game/data")
    s.add_argument("--rules", default=str(DATA / "categories.json"))
    s.set_defaults(func=cmd_export_index)
    s = sub.add_parser("import-calibrations")
    s.add_argument("file")
    s.set_defaults(func=cmd_import_calibrations)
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
