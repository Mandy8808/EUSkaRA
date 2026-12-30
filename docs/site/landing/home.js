// The movie has 24 frames per second and six frames per unit of simulation time.
const movie = document.querySelector(".simulation video");
const button = document.querySelector(".play");
const slider = document.querySelector(".simulation input");
const clock = document.querySelector(".clock");
const motion = matchMedia("(prefers-reduced-motion: reduce)");
const formatter = new Intl.NumberFormat(document.documentElement.lang, {
  minimumFractionDigits: 1, maximumFractionDigits: 1
});

function reflectPlayback() {
  button.classList.toggle("playing", !movie.paused);
  button.title = movie.paused ? button.dataset.play : button.dataset.pause;
  button.setAttribute("aria-label", button.title);
}

function showTime(t) {
  const value = formatter.format(t);
  clock.querySelector("span").textContent = value;
  slider.setAttribute("aria-valuetext", "t = " + value);
  slider.style.setProperty("--progress", (100 * t / slider.max) + "%");
}

function updateTime(seconds = movie.currentTime) {
  const t = Math.min(Number(slider.max), Math.floor(seconds * 24 + 1e-5) / 6);
  slider.value = t;
  showTime(t);
}

function start() {
  movie.play().catch(reflectPlayback);
}

movie.muted = true;
movie.controls = false;
button.hidden = false;
clock.hidden = false;
reflectPlayback();
updateTime();
movie.addEventListener("play", reflectPlayback);
movie.addEventListener("pause", reflectPlayback);
// Prefer the actual frame on screen over the browser's coarser timeupdate clock.
if (movie.requestVideoFrameCallback) {
  function displayFrame(_, frame) {
    updateTime(frame.mediaTime);
    movie.requestVideoFrameCallback(displayFrame);
  }
  movie.requestVideoFrameCallback(displayFrame);
} else {
  movie.addEventListener("timeupdate", () => updateTime());
}
movie.addEventListener("loadedmetadata", () => { slider.hidden = false; });
button.addEventListener("click", () => movie.paused ? start() : movie.pause());
slider.addEventListener("input", () => {
  movie.pause();
  const t = Math.round(slider.valueAsNumber * 6) / 6;
  // Target the centre of the frame to avoid rounding down at frame boundaries.
  movie.currentTime = t / 4 + 0.5 / 24;
  showTime(t);
});
motion.addEventListener("change", () => { if (motion.matches) movie.pause(); });
if (!motion.matches && !navigator.connection?.saveData) start();
