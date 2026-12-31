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
    const noun = spanish ? (count === 1 ? "ficha" : "fichas")
                         : (count === 1 ? "entry" : "entries");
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

// Without JavaScript each view links to its own page, with the original MP4.
for (const tile of document.querySelectorAll(".inline-player")) {
  const video = tile.querySelector("video");
  const views = tile.querySelectorAll("[data-stream]");
  for (const link of views) {
    link.addEventListener("click", event => {
      if (event.ctrlKey || event.shiftKey || event.metaKey || event.altKey || event.button) return;
      event.preventDefault();
      if (link.getAttribute("aria-current") === "true") return;
      for (const view of views) view.setAttribute("aria-current", String(view === link));
      video.pause();
      video.poster = link.dataset.poster;
      video.setAttribute("aria-label", link.dataset.title);
      video.src = link.dataset.stream;
      tile.querySelector(".open-view").href = link.href;
    });
  }
}

for (const button of document.querySelectorAll("[data-copy]")) {
  const group = button.closest(".copy-tools");
  const status = group.querySelector("[role=status]");
  const bib = group.nextElementSibling;
  const cite = button.dataset.copy === "bib";
  button.hidden = false;
  button.addEventListener("click", async () => {
    const value = cite ? bib.querySelector("pre").textContent : location.href.split("#")[0];
    try {
      await navigator.clipboard.writeText(value);
      status.textContent = spanish ? "Copiado" : "Copied";
    } catch {
      if (cite) {
        bib.open = true;
        const text = bib.querySelector("pre");
        text.focus();
        window.getSelection().selectAllChildren(text);
        status.textContent = spanish ? "Copia el texto seleccionado." : "Copy the selected text.";
      } else {
        status.textContent = value;
      }
    }
  });
}
