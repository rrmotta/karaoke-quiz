CREATE TABLE IF NOT EXISTS channels (
    id                  TEXT PRIMARY KEY,          -- ID do canal no YouTube (UC...)
    handle              TEXT,
    title               TEXT,
    name                TEXT,                      -- nome curado em data/channels.json
    language            TEXT,
    priority            INTEGER NOT NULL DEFAULT 3, -- 1 = preferido quando há mais de um vídeo
    title_format        TEXT NOT NULL DEFAULT 'artist_first',
    uploads_playlist_id TEXT,
    last_crawled_at     TEXT
);

CREATE TABLE IF NOT EXISTS songs (
    id              INTEGER PRIMARY KEY,
    artist          TEXT NOT NULL,
    title           TEXT NOT NULL,
    normalized_key  TEXT NOT NULL UNIQUE,         -- artista|música normalizados
    mb_recording_id TEXT,
    mb_artist_id    TEXT,
    release_year    INTEGER,
    artist_type     TEXT,                         -- Person, Group, ...
    artist_gender   TEXT,                         -- Female, Male, ...
    genres          TEXT NOT NULL DEFAULT '[]',   -- JSON
    enriched_at     TEXT,
    lyrics_source   TEXT,
    lyrics_checked_at TEXT
);

CREATE TABLE IF NOT EXISTS videos (
    video_id     TEXT PRIMARY KEY,
    channel_id   TEXT NOT NULL REFERENCES channels(id),
    raw_title    TEXT NOT NULL,
    published_at TEXT,
    duration_s   INTEGER,
    embeddable   INTEGER,
    song_id      INTEGER REFERENCES songs(id),
    fetched_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_videos_song ON videos(song_id);

CREATE TABLE IF NOT EXISTS lyric_lines (
    song_id  INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
    idx      INTEGER NOT NULL,
    start_ms INTEGER NOT NULL,
    text     TEXT NOT NULL,
    PRIMARY KEY (song_id, idx)
);

CREATE TABLE IF NOT EXISTS video_timing (
    video_id      TEXT PRIMARY KEY REFERENCES videos(video_id) ON DELETE CASCADE,
    offset_ms     INTEGER NOT NULL,
    calibrated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS song_categories (
    song_id     INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
    category_id TEXT NOT NULL,
    PRIMARY KEY (song_id, category_id)
);
