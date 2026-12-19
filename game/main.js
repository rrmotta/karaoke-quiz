// Protótipo: toca o vídeo incorporado, pausa no verso da rodada e revela a continuação.
// Usa só o player oficial (YouTube IFrame API); nenhum áudio é baixado.

let player;
let round;
let stopTimer;

const $ = (id) => document.getElementById(id);

async function loadRound() {
  for (const path of ["rounds/round.json", "rounds/sample.json"]) {
    try {
      const res = await fetch(path, { cache: "no-store" });
      if (res.ok) return res.json();
    } catch {
      /* tenta o próximo */
    }
  }
  throw new Error("Nenhuma rodada encontrada em game/rounds/");
}

function renderLyrics(showAnswer) {
  const lead = (round.leadIn || []).map((l) => `<div>${escapeHtml(l)}</div>`).join("");
  const answer = (round.answer || [])
    .map((l) =>
      showAnswer
        ? `<div class="answer">${escapeHtml(l)}</div>`
        : `<div class="answer blank">${"_".repeat(Math.min(l.length, 30))}</div>`,
    )
    .join("");
  $("lyrics").innerHTML = lead + answer;
}

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function setRound(r) {
  round = r;
  clearInterval(stopTimer);
  $("meta").textContent = `${r.category} · ${r.calibrated ? "calibrado" : "sem calibração (tempos aproximados)"}`;
  renderLyrics(false);
  ["reveal", "resume"].forEach((id) => ($(id).disabled = true));
  if (!r.videoId) {
    $("meta").textContent = "Rodada de exemplo sem vídeo: use “Testar com outro vídeo” ou exporte uma rodada.";
    $("play").disabled = true;
    return;
  }
  const cue = { videoId: r.videoId, startSeconds: r.startSeconds };
  if (player) {
    player.cueVideoById(cue);
    $("play").disabled = false;
  } else {
    player = new YT.Player("player", {
      videoId: r.videoId,
      playerVars: { start: Math.floor(r.startSeconds), rel: 0, playsinline: 1 },
      events: { onReady: () => ($("play").disabled = false) },
    });
  }
}

// Verifica o tempo a cada 50 ms e pausa no ponto de parada.
function playUntil(seconds, onStop) {
  clearInterval(stopTimer);
  player.playVideo();
  stopTimer = setInterval(() => {
    if (player.getCurrentTime() >= seconds) {
      player.pauseVideo();
      clearInterval(stopTimer);
      onStop?.();
    }
  }, 50);
}

$("play").addEventListener("click", () => {
  player.seekTo(round.startSeconds, true);
  renderLyrics(false);
  playUntil(round.stopSeconds, () => {
    $("reveal").disabled = false;
  });
});

$("reveal").addEventListener("click", () => {
  renderLyrics(true);
  $("resume").disabled = false;
});

$("resume").addEventListener("click", () => {
  player.seekTo(round.stopSeconds, true);
  if (round.answerEndSeconds) playUntil(round.answerEndSeconds);
  else player.playVideo();
});

$("manual").addEventListener("submit", (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  const num = (k) => (f.get(k) === "" ? undefined : Number(f.get(k)));
  setRound({
    category: "teste manual",
    videoId: f.get("videoId").trim(),
    startSeconds: num("startSeconds") ?? 0,
    stopSeconds: num("stopSeconds"),
    answerEndSeconds: num("answerEndSeconds"),
    leadIn: [],
    answer: f.get("answer") ? [f.get("answer")] : ["(continuação)"],
    calibrated: false,
  });
});

window.onYouTubeIframeAPIReady = async () => {
  try {
    setRound(await loadRound());
  } catch (err) {
    $("meta").textContent = err.message;
  }
};
