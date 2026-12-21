/* Walkthrough player for /guide. No inline scripts: CSP allows script-src 'self'. */
document.addEventListener("DOMContentLoaded", () => {
  const player = document.getElementById("guidePlayer");
  if (!player) return;

  const scenes = Array.from(player.querySelectorAll("[data-scene]"));
  const counter = document.getElementById("guideCounter");
  const progress = document.getElementById("guideProgress");
  const bar = progress ? progress.querySelector("span") : null;
  const prev = document.getElementById("guidePrev");
  const play = document.getElementById("guidePlay");
  const next = document.getElementById("guideNext");
  const jumpButtons = Array.from(document.querySelectorAll("[data-goto]"));

  if (!scenes.length || !counter || !progress || !bar || !prev || !play || !next) {
    return;
  }

  const STEP_MS = 6000;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let index = 0;
  let timer = null;
  let playing = false;
  let hovering = false;
  let focusing = false;

  function render() {
    scenes.forEach((scene, i) => {
      const active = i === index;
      scene.classList.toggle("is-active", active);
      scene.setAttribute("aria-hidden", active ? "false" : "true");
    });

    counter.textContent = `${index + 1} / ${scenes.length}`;
    const percent = Math.round(((index + 1) / scenes.length) * 100);
    progress.setAttribute("aria-valuenow", String(percent));
    bar.style.width = `${percent}%`;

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
    if (playing && !hovering && !focusing && !document.hidden && !reduced) {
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

  function setPlaying(value) {
    playing = value;
    play.textContent = playing ? "Pause" : "Play";
    play.setAttribute("aria-label", playing ? "Pause walkthrough" : "Play walkthrough");
    stop();
    start();
  }

  prev.addEventListener("click", () => show(index - 1));
  next.addEventListener("click", () => show(index + 1));
  play.addEventListener("click", () => setPlaying(!playing));

  jumpButtons.forEach((button) => {
    button.addEventListener("click", () => show(Number(button.dataset.goto)));
  });

  player.addEventListener("mouseenter", () => {
    hovering = true;
    stop();
  });
  player.addEventListener("mouseleave", () => {
    hovering = false;
    start();
  });
  player.addEventListener("focusin", () => {
    focusing = true;
    stop();
  });
  player.addEventListener("focusout", (event) => {
    if (!player.contains(event.relatedTarget)) {
      focusing = false;
      start();
    }
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stop();
    else start();
  });

  document.addEventListener("keydown", (event) => {
    const active = document.activeElement;
    if (active && active !== document.body && !player.contains(active)) return;
    if (event.key === "ArrowRight") show(index + 1);
    else if (event.key === "ArrowLeft") show(index - 1);
    else if (event.key === " ") {
      event.preventDefault();
      setPlaying(!playing);
    }
  });

  render();
  setPlaying(!reduced);
});
