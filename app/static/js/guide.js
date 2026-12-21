/* Video-style walkthrough player for /guide. No inline scripts: CSP allows script-src 'self'. */
document.addEventListener("DOMContentLoaded", () => {
  const player = document.getElementById("guidePlayer");
  if (!player) return;

  const scenes = Array.from(player.querySelectorAll("[data-scene]"));
  const counter = document.getElementById("guideCounter");
  const time = document.getElementById("guideTime");
  const progress = document.getElementById("guideProgress");
  const bar = progress ? progress.querySelector("span") : null;
  const prev = document.getElementById("guidePrev");
  const play = document.getElementById("guidePlay");
  const next = document.getElementById("guideNext");
  const restart = document.getElementById("guideRestart");
  const overlay = document.getElementById("guideOverlay");
  const videoPlay = document.getElementById("guideVideoPlay");
  const jumpButtons = Array.from(document.querySelectorAll("[data-goto]"));

  if (!scenes.length || !counter || !progress || !bar || !prev || !play || !next ||
      !restart || !overlay || !videoPlay) {
    return;
  }

  const STEP_MS = 6000;
  const videoLength = scenes.length * STEP_MS;
  let index = 0;
  let timer = null;
  let playing = false;
  let hasStarted = false;

  function clock(ms) {
    const total = Math.max(0, Math.floor(ms / 1000));
    const minutes = Math.floor(total / 60).toString().padStart(2, "0");
    const seconds = (total % 60).toString().padStart(2, "0");
    return `${minutes}:${seconds}`;
  }

  function render() {
    scenes.forEach((scene, i) => {
      const active = i === index;
      scene.classList.toggle("is-active", active);
      scene.setAttribute("aria-hidden", active ? "false" : "true");
    });

    counter.textContent = `${index + 1} / ${scenes.length}`;
    const percent = scenes.length > 1 ? Math.round((index / (scenes.length - 1)) * 100) : 100;
    progress.setAttribute("aria-valuenow", String(percent));
    bar.style.width = `${percent}%`;
    if (time) time.textContent = `${clock(index * STEP_MS)} / ${clock(videoLength)}`;

    jumpButtons.forEach((button) => {
      const active = Number(button.dataset.goto) === index;
      button.classList.toggle("is-active", active);
      if (button.classList.contains("guide-dot-btn")) {
        button.setAttribute("aria-current", active ? "step" : "false");
      }
    });
  }

  function stop() {
    if (timer) {
      window.clearInterval(timer);
      timer = null;
    }
  }

  function start() {
    if (playing && !document.hidden) {
      stop();
      timer = window.setInterval(() => show(index + 1), STEP_MS);
    }
  }

  function show(position) {
    index = (position + scenes.length) % scenes.length;
    render();
    stop();
    start();
  }

  function hideOverlay() {
    overlay.classList.add("is-hidden");
    overlay.setAttribute("aria-hidden", "true");
  }

  function beginManually() {
    if (!hasStarted) {
      hasStarted = true;
      hideOverlay();
    }
  }

  function setPlaying(value) {
    playing = value;
    play.textContent = playing ? "Pause" : "Play";
    play.setAttribute("aria-label", playing ? "Pause walkthrough" : "Play walkthrough");
    if (hasStarted) hideOverlay();
    stop();
    start();
  }

  function startVideo() {
    hasStarted = true;
    hideOverlay();
    show(0);
    setPlaying(true);
  }

  prev.addEventListener("click", () => {
    beginManually();
    show(index - 1);
  });
  next.addEventListener("click", () => {
    beginManually();
    show(index + 1);
  });
  play.addEventListener("click", () => {
    if (!hasStarted) startVideo();
    else setPlaying(!playing);
  });
  restart.addEventListener("click", startVideo);
  videoPlay.addEventListener("click", startVideo);

  jumpButtons.forEach((button) => {
    button.addEventListener("click", () => {
      beginManually();
      show(Number(button.dataset.goto));
    });
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stop();
    else start();
  });

  document.addEventListener("keydown", (event) => {
    const active = document.activeElement;
    if (active && active !== document.body && !player.contains(active)) return;
    if (event.key === "ArrowRight") {
      beginManually();
      show(index + 1);
    } else if (event.key === "ArrowLeft") {
      beginManually();
      show(index - 1);
    } else if (event.key === " ") {
      event.preventDefault();
      if (!hasStarted) startVideo();
      else setPlaying(!playing);
    }
  });

  render();
  setPlaying(false);
});
