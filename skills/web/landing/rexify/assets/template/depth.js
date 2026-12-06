// depth.js: drives the optional 3D layer in depth.css (`build_page.py --depth`).
// - Each [data-depth] element gets --p: 0 as it enters the bottom of the window, 1 once it
//   is well inside. [data-depth="hero"] counts from the top of the page instead.
// - Cards follow a fine pointer (--mx, --my) for the tilt and glare.
// With prefers-reduced-motion, --p is set once to a still value and nothing moves.
{
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const scenes = Array.from(document.querySelectorAll("[data-depth]"));
  const clamp = (v) => Math.max(0, Math.min(1, v));

  const update = () => {
    const vh = window.innerHeight;
    for (const el of scenes) {
      let p;
      if (el.dataset.depth === "hero") {
        p = clamp(window.scrollY / (vh * 0.7));
      } else {
        p = clamp((vh - el.getBoundingClientRect().top) / (vh * 0.75));
      }
      el.style.setProperty("--p", p.toFixed(3));
    }
  };

  if (reduce) {
    for (const el of scenes) el.style.setProperty("--p", el.dataset.depth === "hero" ? "0.6" : "1");
  } else {
    let queued = false;
    const onScroll = () => {
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => { queued = false; update(); });
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    update();

    if (window.matchMedia("(pointer: fine)").matches) {
      for (const card of document.querySelectorAll(".depth .card")) {
        card.addEventListener("pointermove", (e) => {
          const r = card.getBoundingClientRect();
          card.style.setProperty("--mx", ((e.clientX - r.left) / r.width - 0.5).toFixed(3));
          card.style.setProperty("--my", ((e.clientY - r.top) / r.height - 0.5).toFixed(3));
          card.classList.add("is-live");
        });
        card.addEventListener("pointerleave", () => {
          card.style.setProperty("--mx", "0");
          card.style.setProperty("--my", "0");
          card.classList.remove("is-live");
        });
      }
    }
  }
}
