// Envolve o player oficial do YouTube (IFrame API). Nada é baixado: o vídeo toca no próprio player,
// que precisa continuar visível (Termos da API do YouTube).

const apiReady = new Promise((resolve) => {
  if (window.YT?.Player) return resolve();
  const prev = window.onYouTubeIframeAPIReady;
  window.onYouTubeIframeAPIReady = () => {
    prev?.();
    resolve();
  };
  const tag = document.createElement("script");
  tag.src = "https://www.youtube.com/iframe_api";
  document.head.append(tag);
});

export class Player {
  constructor(elementId) {
    this.elementId = elementId;
    this.timer = null;
    this.ready = null;
  }

  async load(videoId, startSeconds = 0) {
    await apiReady;
    this.stop();
    if (!this.ready) {
      this.ready = new Promise((resolve, reject) => {
        this.yt = new YT.Player(this.elementId, {
          videoId,
          playerVars: { start: Math.floor(startSeconds), rel: 0, playsinline: 1 },
          events: {
            onReady: () => resolve(),
            onError: (e) => this.onError?.(e.data),
          },
        });
        setTimeout(() => reject(new Error("O player do YouTube não carregou")), 15000);
      });
      return this.ready;
    }
    await this.ready;
    this.yt.cueVideoById({ videoId, startSeconds });
  }

  get currentTime() {
    return this.yt?.getCurrentTime?.() ?? 0;
  }

  play(fromSeconds) {
    if (fromSeconds !== undefined) this.yt.seekTo(fromSeconds, true);
    this.yt.playVideo();
  }

  pause() {
    this.yt?.pauseVideo();
  }

  /** Toca de `from` até `until` (segundos) e chama onStop ao pausar. */
  playSegment(from, until, onStop) {
    this.stop();
    this.play(from);
    this.timer = setInterval(() => {
      if (this.currentTime >= until) {
        this.pause();
        this.stop();
        onStop?.();
      }
    }, 50);
  }

  stop() {
    clearInterval(this.timer);
    this.timer = null;
  }
}
