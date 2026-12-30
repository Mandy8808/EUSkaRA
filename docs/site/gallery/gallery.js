"use strict";

const controls = document.querySelector(".filter-row");
const spanish = document.documentElement.lang === "es";
const motion = matchMedia("(prefers-reduced-motion: reduce)");
let stopPreview = () => {};

if (controls) {
  const buttons = [...controls.querySelectorAll("button")];
  const cards = [...document.querySelectorAll("#collection .tile")];
  const language = document.querySelector(".lang a");
  const alternate = language.getAttribute("href");

  function filter() {
    stopPreview();
    const selected = new URLSearchParams(location.search).get("filter");
    const key = buttons.some(b => b.dataset.filter === selected) ? selected : "all";
    for (const button of buttons) {
      button.setAttribute("aria-pressed", String(button.dataset.filter === key));
    }
    let count = 0;
    for (const card of cards) {
      card.hidden = key !== "all" && !card.dataset.tags.split(" ").includes(key);
      if (!card.hidden) count++;
    }
    const noun = spanish ? (count === 1 ? "simulación" : "simulaciones")
                         : (count === 1 ? "simulation" : "simulations");
    controls.querySelector("[role=status]").textContent = count + " " + noun;
    language.href = alternate + (key === "all" ? "" : "?filter=" + key);
  }

  for (const button of buttons) {
    button.addEventListener("click", () => {
      if (button.getAttribute("aria-pressed") === "true") return;
      const url = new URL(location.href);
      if (button.dataset.filter === "all") url.searchParams.delete("filter");
      else url.searchParams.set("filter", button.dataset.filter);
      history.pushState(null, "", url);
      filter();
    });
  }
  window.addEventListener("popstate", filter);
  filter();
  controls.hidden = false;
}

// Only the hovered card gets a decoder. Keep the poster on touch and slow connections.
const pointer = matchMedia("(hover: hover) and (pointer: fine)");
for (const link of document.querySelectorAll("[data-preview]")) {
  const frame = link.querySelector(".frame");
  link.addEventListener("pointerenter", event => {
    if (event.pointerType === "touch" || !pointer.matches || motion.matches ||
        navigator.connection?.saveData) return;
    stopPreview();
    const clip = document.createElement("video");
    clip.muted = true;
    clip.playsInline = true;
    clip.setAttribute("aria-hidden", "true");
    let timer = setTimeout(() => {
      frame.append(clip);
      clip.src = link.dataset.preview;
      clip.play().catch(stopPreview);
      timer = setTimeout(stopPreview, 6000);
    }, 350);

    stopPreview = () => {
      clearTimeout(timer);
      if (clip.isConnected) {
        clip.pause();
        clip.removeAttribute("src");
        clip.load();
        clip.remove();
      }
      stopPreview = () => {};
    };
    clip.addEventListener("playing", () => clip.classList.add("playing"), { once: true });
    clip.addEventListener("ended", stopPreview, { once: true });
  });
  link.addEventListener("pointerleave", () => stopPreview());
}
window.addEventListener("pagehide", () => stopPreview());
document.addEventListener("visibilitychange", () => { if (document.hidden) stopPreview(); });
motion.addEventListener("change", () => stopPreview());

// Entering through the play control is distinct from reading the scientific notes.
const player = document.querySelector("#player video");
if (player && location.hash === "#player" && !motion.matches) {
  player.muted = true;
  player.play().catch(() => { /* The native controls remain available. */ });
}
