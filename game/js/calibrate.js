import { config } from "../config.js";
import { CALIBRATIONS_KEY } from "./storage.js";
import { normalize, offsetFromTaps } from "./lib.js";
import { Player } from "./player.js";

const $ = (id) => document.getElementById(id);
const player = new Player("player");
const state = { index: null, channels: new Map(), song: null, video: null, lines: [], next: 0, taps: [] };

const load = () => JSON.parse(localStorage.getItem(CALIBRATIONS_KEY) || "{}");
const store = (obj) => localStorage.setItem(CALIBRATIONS_KEY, JSON.stringify(obj));
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function isCalibrated(video) {
  return video.offsetMs != null || Object.hasOwn(load(), video.videoId);
}

function renderSongs() {
  const q = normalize($("q").value);
  const pending = $("only-pending").checked;
  const songs = state.index.songs
    .filter((s) => s.hasLyrics)
    .filter((s) => !q || normalize(`${s.artist} ${s.title}`).includes(q))
    .filter((s) => !pending || s.videos.some((v) => !isCalibrated(v)))
    .slice(0, 100);
  $("songs").innerHTML = songs.length
    ? songs.map((s) => `<li><button data-song="${s.id}">${esc(s.title)} · ${esc(s.artist)}</button></li>`).join("")
    : `<li class="muted">Nenhuma música com letra para calibrar. Gere o índice com <code>catalog export-index</code>.</li>`;
}

function renderSaved() {
  const saved = load();
  const n = Object.keys(saved).length;
  $("count").textContent = `(${n})`;
  $("saved-list").textContent = n
    ? Object.entries(saved).map(([v, o]) => `catalog calibrate ${v} ${o}`).join("\n")
    : "Nenhuma ainda.";
}

async function selectSong(song, video) {
  state.song = song;
  state.video = video || song.videos.find((v) => !isCalibrated(v)) || song.videos[0];
  state.taps = [];
  state.next = 0;
  $("work").hidden = false;
  $("now").textContent = `${song.title} · ${song.artist}`;
  $("videos").innerHTML = song.videos
    .map((v, i) => `<option value="${i}" ${v === state.video ? "selected" : ""}>${esc(state.channels.get(v.channelId)?.name || v.channelId)}${isCalibrated(v) ? " ✓" : ""}</option>`)
    .join("");
  const res = await fetch(config.lyricsUrl(song.id));
  state.lines = res.ok ? await res.json() : [];
  await player.load(state.video.videoId, 0);
  renderLines();
  $("work").scrollIntoView({ behavior: "smooth" });
}

function currentOffset() {
  return offsetFromTaps(state.taps);
}

function renderLines() {
  const tapped = new Set(state.taps.map((t) => t.idx));
  $("lines").innerHTML = state.lines
    .map(([ms, text], i) => {
      const cls = [i === state.next && "next", tapped.has(i) && "tapped"].filter(Boolean).join(" ");
      return `<li class="${cls}" data-idx="${i}"><span class="muted">${(ms / 1000).toFixed(2)}s</span> ${esc(text)}</li>`;
    })
    .join("");
  const off = currentOffset();
  const saved = load()[state.video.videoId] ?? state.video.offsetMs;
  $("offset").textContent =
    off == null
      ? saved != null ? `Offset atual: ${saved} ms. Marque versos para recalibrar.` : "Marque o início dos versos."
      : `Offset: ${off > 0 ? "+" : ""}${off} ms (${state.taps.length} ${state.taps.length > 1 ? "marcações" : "marcação"})`;
  $("test").disabled = off == null;
  $("save").disabled = off == null;
  $("lines").querySelector(".next")?.scrollIntoView({ block: "nearest" });
}

function mark() {
  if (!state.lines.length || state.next >= state.lines.length) return;
  state.taps = state.taps.filter((t) => t.idx !== state.next);
  state.taps.push({ idx: state.next, lineMs: state.lines[state.next][0], videoSeconds: player.currentTime });
  state.next += 1;
  renderLines();
}

$("q").addEventListener("input", renderSongs);
$("only-pending").addEventListener("change", renderSongs);
$("songs").addEventListener("click", (e) => {
  const id = e.target.closest("[data-song]")?.dataset.song;
  if (id) selectSong(state.index.songs.find((s) => String(s.id) === id));
});
$("videos").addEventListener("change", (e) => selectSong(state.song, state.song.videos[Number(e.target.value)]));
$("lines").addEventListener("click", (e) => {
  const li = e.target.closest("[data-idx]");
  if (!li) return;
  state.next = Number(li.dataset.idx);
  renderLines();
});
$("play").addEventListener("click", (e) => {
  e.currentTarget.blur();
  player.play();
});
$("mark").addEventListener("click", mark);
$("undo").addEventListener("click", () => {
  const last = state.taps.pop();
  if (last) state.next = last.idx;
  renderLines();
});
$("test").addEventListener("click", () => {
  // Toca 4 s antes de um verso do meio e pausa exatamente onde a rodada pararia.
  const i = Math.min(state.lines.length - 1, Math.max(1, Math.floor(state.lines.length / 2)));
  const stop = (state.lines[i][0] + currentOffset()) / 1000;
  player.playSegment(Math.max(0, stop - 4), stop);
  state.next = i;
  renderLines();
});
$("save").addEventListener("click", () => {
  const saved = load();
  saved[state.video.videoId] = currentOffset();
  store(saved);
  renderSaved();
  renderSongs();
  $("offset").textContent += " · salvo ✓";
});
$("download").addEventListener("click", () => {
  const items = Object.entries(load()).map(([videoId, offsetMs]) => ({ videoId, offsetMs }));
  const blob = new Blob([JSON.stringify(items, null, 2)], { type: "application/json" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "calibrations.json" });
  a.click();
  URL.revokeObjectURL(a.href);
});
$("clear").addEventListener("click", () => {
  if (confirm("Apagar as calibrações salvas neste navegador?")) {
    store({});
    renderSaved();
    renderSongs();
  }
});
document.addEventListener("keydown", (e) => {
  // Espaço marca o verso mesmo com o foco num botão (e não "clica" o botão de novo).
  if (e.code === "Space" && !$("work").hidden && !["INPUT", "SELECT", "TEXTAREA"].includes(e.target.tagName)) {
    e.preventDefault();
    if (!e.repeat) mark();
  }
});

(async () => {
  const res = await fetch(config.indexUrl, { cache: "no-store" });
  state.index = await res.json();
  for (const c of state.index.channels) state.channels.set(c.id, c);
  renderSongs();
  renderSaved();
})();
