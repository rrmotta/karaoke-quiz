import { config } from "../config.js";
import { applyLocalCalibrations, buildRound, filterLiveResults, randomSong, searchSongs } from "./lib.js";
import { Player } from "./player.js";
import { CALIBRATIONS_KEY } from "./storage.js";

const $ = (id) => document.getElementById(id);
const player = new Player("player");
const state = { index: null, channels: new Map(), song: null, video: null, lines: null, round: null };

function localCalibrations() {
  try {
    return JSON.parse(localStorage.getItem(CALIBRATIONS_KEY) || "{}");
  } catch {
    return {};
  }
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

async function init() {
  const res = await fetch(config.indexUrl, { cache: "no-store" });
  if (!res.ok) throw new Error(`Não consegui ler ${config.indexUrl}`);
  state.index = applyLocalCalibrations(await res.json(), localCalibrations());
  for (const c of state.index.channels) state.channels.set(c.id, c);

  for (const c of state.index.categories) {
    $("category").append(new Option(c.name, c.id));
  }
  const n = state.index.songs.length;
  const withLyrics = state.index.songs.filter((s) => s.hasLyrics).length;
  $("status").textContent = n
    ? `${n} músicas tocáveis · ${withLyrics} com letra sincronizada · ${state.index.channels.length} canais`
    : "Catálogo vazio. Rode no catalog/: crawl, enrich, lyrics, categorize e export-index.";
  render();
}

function render() {
  const query = $("q").value;
  const songs = searchSongs(state.index, query, {
    category: $("category").value,
    onlyWithLyrics: $("only-lyrics").checked,
  });
  $("results").innerHTML = songs
    .map((s) => {
      const calibrated = s.videos[0].offsetMs != null;
      const badges = [
        s.year && `<span class="badge">${s.year}</span>`,
        s.hasLyrics ? `<span class="badge ok">letra</span>` : `<span class="badge">sem letra</span>`,
        calibrated && `<span class="badge ok">calibrado</span>`,
        s.videos.length > 1 && `<span class="badge">${s.videos.length} versões</span>`,
      ]
        .filter(Boolean)
        .join(" ");
      return `<li><button data-song="${s.id}"><strong>${escapeHtml(s.title)}</strong> · ${escapeHtml(s.artist)}</button> ${badges}</li>`;
    })
    .join("");
  liveSearch(query, songs.length);
}

let liveTimer;
function liveSearch(query, localCount) {
  clearTimeout(liveTimer);
  $("live-results").innerHTML = "";
  $("live-hint").hidden = true;
  if (!query.trim() || localCount > 0) return;
  if (!config.youtubeApiKey) {
    $("live-hint").hidden = false;
    $("live-hint").textContent = "Nada no catálogo local. (Busca ao vivo desativada: defina youtubeApiKey em config.js.)";
    return;
  }
  liveTimer = setTimeout(async () => {
    $("live-hint").hidden = false;
    $("live-hint").textContent = "Buscando nos canais de karaokê…";
    const params = new URLSearchParams({
      part: "snippet", type: "video", videoEmbeddable: "true", maxResults: "25",
      q: `${query} karaoke`, key: config.youtubeApiKey,
    });
    try {
      const res = await fetch(`https://www.googleapis.com/youtube/v3/search?${params}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error?.message || res.status);
      const found = filterLiveResults(data.items || [], [...state.channels.keys()]);
      $("live-hint").textContent = found.length
        ? "Do YouTube (ainda não catalogado; sem letra sincronizada):"
        : "Nada encontrado nos canais curados.";
      $("live-results").innerHTML = found
        .map((v) => `<li><button data-live="${v.videoId}" data-channel="${v.channelId}">${escapeHtml(v.title)}</button> <span class="badge">${escapeHtml(v.channelTitle)}</span></li>`)
        .join("");
    } catch (err) {
      $("live-hint").textContent = `Busca ao vivo falhou: ${err.message}`;
    }
  }, 400);
}

async function selectSong(song, video = song.videos[0]) {
  state.song = song;
  state.video = video;
  state.lines = null;
  state.round = null;
  $("stage").hidden = false;
  $("now").textContent = `${song.title} · ${song.artist}`;
  const channel = state.channels.get(video.channelId);
  $("now-meta").textContent = [
    channel?.name,
    video.offsetMs != null ? "calibrado" : "sem calibração (tempos aproximados)",
    song.categories.join(", "),
  ].filter(Boolean).join(" · ");

  $("video-choice").hidden = song.videos.length < 2;
  $("videos").innerHTML = song.videos
    .map((v, i) => `<option value="${i}" ${v === video ? "selected" : ""}>${escapeHtml(state.channels.get(v.channelId)?.name || v.channelId)}${v.offsetMs != null ? " ✓" : ""}</option>`)
    .join("");

  if (song.hasLyrics) {
    const res = await fetch(config.lyricsUrl(song.id));
    state.lines = res.ok ? await res.json() : null;
  }
  newRound();
  await player.load(video.videoId, state.round?.startSeconds ?? 0);
  $("play-full").disabled = false;
  $("play-round").disabled = !state.round;
  $("new-round").disabled = !state.round;
  $("stage").scrollIntoView({ behavior: "smooth" });
}

function newRound() {
  state.round = state.lines
    ? buildRound(state.lines, state.video.offsetMs, { leadIn: config.leadInLines, answer: config.answerLines })
    : null;
  renderLyrics(false);
  $("reveal").disabled = true;
  $("resume").disabled = true;
}

function renderLyrics(showAnswer) {
  const r = state.round;
  if (!r) {
    $("lyrics").innerHTML = `<p class="muted">${state.lines ? "Letra curta demais para uma rodada." : "Sem letra sincronizada: só reprodução."}</p>`;
    return;
  }
  const lead = r.leadIn.map((l) => `<div>${escapeHtml(l)}</div>`).join("");
  const answer = r.answer
    .map((l) => (showAnswer ? `<div class="answer">${escapeHtml(l)}</div>` : `<div class="answer blank">${"_".repeat(Math.min(l.length, 30))}</div>`))
    .join("");
  $("lyrics").innerHTML = lead + answer;
}

$("q").addEventListener("input", render);
$("category").addEventListener("change", render);
$("only-lyrics").addEventListener("change", render);
$("random").addEventListener("click", () => {
  const song = randomSong(state.index, { category: $("category").value });
  if (song) selectSong(song);
  else $("status").textContent = "Nenhuma música com letra nessa categoria ainda.";
});
$("results").addEventListener("click", (e) => {
  const id = e.target.closest("[data-song]")?.dataset.song;
  if (id) selectSong(state.index.songs.find((s) => String(s.id) === id));
});
$("live-results").addEventListener("click", (e) => {
  const btn = e.target.closest("[data-live]");
  if (!btn) return;
  const song = {
    id: null, artist: "", title: btn.textContent, categories: [], hasLyrics: false,
    videos: [{ videoId: btn.dataset.live, channelId: btn.dataset.channel, offsetMs: null }],
  };
  selectSong(song);
});
$("videos").addEventListener("change", (e) => selectSong(state.song, state.song.videos[Number(e.target.value)]));
$("play-round").addEventListener("click", () => {
  renderLyrics(false);
  player.playSegment(state.round.startSeconds, state.round.stopSeconds, () => ($("reveal").disabled = false));
});
$("reveal").addEventListener("click", () => {
  renderLyrics(true);
  $("resume").disabled = false;
});
$("resume").addEventListener("click", () => {
  player.playSegment(state.round.stopSeconds, state.round.answerEndSeconds);
});
$("new-round").addEventListener("click", newRound);
$("play-full").addEventListener("click", () => {
  player.stop();
  player.play(0);
});
player.onError = (code) => {
  $("now-meta").textContent = `O YouTube recusou este vídeo (erro ${code}). Ele pode ter saído do ar ou bloqueado incorporação; tente outra versão.`;
};

init().catch((err) => {
  $("status").textContent = err.message;
});
