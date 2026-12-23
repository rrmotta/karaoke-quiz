// Funções puras compartilhadas pelo jogo e pela calibração (testadas em game/tests/).

/** Mesma normalização do catálogo (catalog/titles.py): minúsculas, sem acento e sem pontuação. */
export function normalize(text) {
  return (text || "")
    .normalize("NFKD")
    .replace(/[^\x00-\x7f]/g, "")
    .toLowerCase()
    .replace(/\b(feat\.?|ft\.?|featuring)\b.*/, "")
    .replace(/[^a-z0-9 ]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * Busca músicas no índice por artista e/ou título.
 * Todas as palavras digitadas precisam aparecer; títulos/artistas que começam com a busca vêm antes.
 */
export function searchSongs(index, query, { category = "", limit = 50, onlyWithLyrics = false } = {}) {
  const q = normalize(query);
  const tokens = q ? q.split(" ") : [];
  const results = [];
  for (const song of index.songs || []) {
    if (category && !song.categories.includes(category)) continue;
    if (onlyWithLyrics && !song.hasLyrics) continue;
    const artist = normalize(song.artist);
    const title = normalize(song.title);
    const hay = `${artist} ${title}`;
    if (!tokens.every((t) => hay.includes(t))) continue;
    let score = 0;
    if (q && (title === q || artist === q)) score += 100;
    if (q && (title.startsWith(q) || artist.startsWith(q))) score += 50;
    if (song.hasLyrics) score += 10;
    if (song.videos.some((v) => v.offsetMs !== null && v.offsetMs !== undefined)) score += 5;
    results.push({ song, score });
  }
  results.sort(
    (a, b) => b.score - a.score || a.song.artist.localeCompare(b.song.artist) || a.song.title.localeCompare(b.song.title),
  );
  return results.slice(0, limit).map((r) => r.song);
}

/** Aplica calibrações feitas no navegador (ainda não importadas no catálogo) e reordena os vídeos. */
export function applyLocalCalibrations(index, calibrations) {
  for (const song of index.songs || []) {
    for (const v of song.videos) {
      if (Object.hasOwn(calibrations, v.videoId)) v.offsetMs = calibrations[v.videoId];
    }
    song.videos.sort((a, b) => (a.offsetMs == null) - (b.offsetMs == null));
  }
  return index;
}

export function randomSong(index, { category = "", rng = Math.random } = {}) {
  const pool = (index.songs || []).filter((s) => s.hasLyrics && (!category || s.categories.includes(category)));
  return pool.length ? pool[Math.floor(rng() * pool.length)] : null;
}

/**
 * Monta a rodada "continue a música" (mesma regra de catalog/rounds.py).
 * lines: [[início_ms, texto], ...] no tempo da gravação original; offsetMs: ajuste do vídeo.
 */
export function buildRound(lines, offsetMs = 0, { leadIn = 4, answer = 2, rng = Math.random } = {}) {
  const first = leadIn;
  const last = lines.length - answer - 1;
  if (last < first) return null;
  const stop = first + Math.floor(rng() * (last - first + 1));
  const sec = (ms) => Math.round(Math.max(0, ms + (offsetMs || 0)) / 10) / 100;
  return {
    startSeconds: sec(lines[stop - leadIn][0]),
    stopSeconds: sec(lines[stop][0]),
    answerEndSeconds: sec(lines[stop + answer][0]),
    leadIn: lines.slice(stop - leadIn, stop).map((l) => l[1]),
    answer: lines.slice(stop, stop + answer).map((l) => l[1]),
  };
}

/**
 * Calcula o offset de um vídeo a partir das marcações feitas na calibração.
 * taps: [{ lineMs, videoSeconds }]; usa a mediana para ignorar uma marcação atrasada.
 */
export function offsetFromTaps(taps) {
  if (!taps.length) return null;
  const diffs = taps.map((t) => Math.round(t.videoSeconds * 1000 - t.lineMs)).sort((a, b) => a - b);
  const mid = Math.floor(diffs.length / 2);
  return diffs.length % 2 ? diffs[mid] : Math.round((diffs[mid - 1] + diffs[mid]) / 2);
}

/** Filtra resultados da busca ao vivo do YouTube para os canais curados. */
export function filterLiveResults(items, allowedChannelIds) {
  const allowed = new Set(allowedChannelIds);
  return items
    .filter((it) => it.id?.videoId && allowed.has(it.snippet?.channelId))
    .map((it) => ({
      videoId: it.id.videoId,
      channelId: it.snippet.channelId,
      title: decodeEntities(it.snippet.title),
      channelTitle: it.snippet.channelTitle,
    }));
}

function decodeEntities(s) {
  return s.replace(/&(amp|quot|#39|lt|gt);/g, (_, e) => ({ amp: "&", quot: '"', "#39": "'", lt: "<", gt: ">" })[e]);
}
