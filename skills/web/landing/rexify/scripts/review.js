#!/usr/bin/env node
// Review a built landing page the way a visitor would see it.
//
//   node review.js landing/index.html [--out-dir DIR] [--widths 1440,1280,1024,390]
//
// The screenshots and review.json go to --out-dir, else to review/ beside the page
// (landing/review/ for landing/index.html), wherever it is run from.
//
// For each width: a full-page screenshot (review-<width>.png), and checks for images that
// fail to load, images without alt text, content wider than the window (sideways
// scroll) and script errors (such as a broken depth.js). At laptop widths (1280 and up) it
// also fails a product shot ([data-shot]) whose text would read below 11px: the shot's
// smallest text (data-text, default 16px) times how far it is scaled from its design width
// (data-width; else a video's own width, or half an image's pixels, for --scale 2 stills). Writes review.json and prints a one-line summary. Exit code 1 when any check
// fails. Look at the screenshots too: contrast, rhythm and crops still need eyes.
//
// What a person sees, beyond widths:
// --screens 1280x720,1440x900,...  real screen shapes (default: 1280x720, 1440x900, 1512x982,
//   1920x1080, 2560x1440 and a short, wide 2000x1100). A screenshot of each first screen
//   (screen-WxH.png), and the hero's product shot checked against it: it fails when the shot
//   starts below the first screen, and, on a panels page (which holds the shot to the
//   window), when it is taller than the window (less a pinned nav), so it is never seen whole; on a stacked page
//   that is a note. How far a visitor scrolls to see the rest is a note.
// Both modes: a page with a dark/light switch ([data-mode-switch]) is reviewed again at every
//   width with the switch flipped (review-WIDTH-switched.png, "switched" in review.json).
// Motion (needs ffmpeg): every video needs a poster and must not open on an empty frame; a
//   poster that differs from the first frame (the picture jumps when it starts) and a loop
//   whose last frame differs from its first (it jumps when it repeats) are notes.
// Weight: what the first load fetches, against --budget MB (default 15), and it fails when a
//   hidden picture or video is fetched (it should wait, e.g. loading="lazy" or data-src).
"use strict";
const fs = require("fs");
const path = require("path");

const DEFAULT_SCREENS = [[1280, 720], [1440, 900], [1512, 982], [1920, 1080], [2560, 1440], [2000, 1100]];

function parseArgs(argv) {
  const opts = { outDir: null, widths: [1440, 1280, 1024, 390], files: [], screens: DEFAULT_SCREENS, budget: 15 };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`${a} needs a value`);
      return argv[++i];
    };
    if (a === "--out-dir") opts.outDir = next();
    else if (a === "--widths") opts.widths = next().split(",").map(Number);
    else if (a === "--screens") opts.screens = next().split(",").map((x) => x.split("x").map(Number));
    else if (a === "--budget") opts.budget = Number(next());
    else if (a.startsWith("--")) throw new Error(`unknown option ${a}`);
    else opts.files.push(a);
  }
  if (opts.files.length !== 1) throw new Error("give the page's index.html");
  if (!fs.existsSync(opts.files[0])) throw new Error(`no such file: ${opts.files[0]}`);
  if (!opts.widths.every((w) => w > 0)) throw new Error("--widths takes numbers, e.g. 1440,1024,390");
  if (!opts.screens.every((x) => x.length === 2 && x[0] > 0 && x[1] > 0)) throw new Error("--screens takes WxH, e.g. 1440x900,1920x1080");
  if (!(opts.budget > 0)) throw new Error("--budget takes megabytes, e.g. 15");
  if (!opts.outDir) opts.outDir = path.join(path.dirname(path.resolve(opts.files[0])), "review");
  return opts;
}

// Runs in the page.
const MIN_TEXT = 11;
const LAPTOP = 1280;

async function inspect({ width, laptop, minText }) {
  // load every picture now (a lazy one that has not started can look complete and empty)
  await Promise.all(Array.from(document.images).map((img) => {
    if (img.complete && img.naturalWidth > 0) return null;
    const done = new Promise((r) => {
      img.addEventListener("load", r, { once: true });
      img.addEventListener("error", r, { once: true });
      setTimeout(r, 3000);
    });
    img.loading = "eager";
    if (img.getAttribute("src")) img.src = img.getAttribute("src");
    return done;
  }));
  // broken where it is shown: a picture hidden in this mode is checked in the other
  const brokenImages = Array.from(document.images)
    .filter((img) => img.getClientRects().length > 0 && img.complete && img.naturalWidth === 0)
    .map((img) => img.getAttribute("src"));
  const missingAlt = Array.from(document.images)
    .filter((img) => !img.hasAttribute("alt"))
    .map((img) => img.getAttribute("src"));
  // body hides sideways overflow; lift that to see whether anything sticks out.
  const saved = document.body.style.overflowX;
  document.body.style.overflowX = "visible";
  const overflow = Math.max(0, document.documentElement.scrollWidth - window.innerWidth);
  document.body.style.overflowX = saved;
  const smallShots = width >= laptop ? await smallText() : [];
  return { brokenImages, missingAlt, overflow, smallShots };

  async function smallText() {
    const loaded = (el) => new Promise((r) => {
      if (el.readyState >= 1) return r();
      el.addEventListener("loadedmetadata", r, { once: true });
      el.addEventListener("error", r, { once: true });
      setTimeout(r, 3000);
    });
    const natural = (src) => new Promise((r) => {
      const i = new Image();
      i.onload = () => r([i.naturalWidth, i.naturalHeight]);
      i.onerror = () => r([0, 0]);
      i.src = src;
    });
    const found = [];
    for (const el of document.querySelectorAll("[data-shot]")) {
      const box = el.getBoundingClientRect();
      if (!box.width || !box.height) continue;
      let w = 0, h = 0, design = Number(el.dataset.width) || 0;
      if (el.tagName === "VIDEO") {
        await loaded(el);
        if (el.videoWidth) { [w, h] = [el.videoWidth, el.videoHeight]; design = design || w; }
        else if (el.poster) { [w, h] = await natural(el.poster); design = design || w / 2; }
      } else {
        [w, h] = [el.naturalWidth, el.naturalHeight];
        design = design || w / 2;
      }
      if (!w || !h || !design) continue;
      const designH = design * h / w;
      const fit = getComputedStyle(el).objectFit;
      const sx = box.width / design, sy = box.height / designH;
      const scale = fit === "cover" ? Math.max(sx, sy) : fit === "contain" || fit === "scale-down" ? Math.min(sx, sy) : sx;
      const text = (Number(el.dataset.text) || 16) * scale;
      if (text < minText) {
        found.push({ src: el.getAttribute("src"), text: Math.round(text * 10) / 10 });
      }
    }
    return found;
  }
}

// Runs in the page: the hero's biggest product shot against the first screen.
function heroFit() {
  const hero = document.querySelector('[data-section="hero"]');
  const shown = (el) => el.getClientRects().length > 0 && getComputedStyle(el).display !== "none"
    && getComputedStyle(el).visibility !== "hidden";
  const shots = hero ? [...hero.querySelectorAll("[data-shot]")].filter(shown) : [];
  if (!shots.length) return { found: false };
  // the part of an element its clipping ancestors let through
  const visible = (el) => {
    let r = el.getBoundingClientRect();
    let box = { top: r.top, left: r.left, bottom: r.bottom, right: r.right };
    for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
      const cs = getComputedStyle(a);
      if (cs.overflowX !== "visible" || cs.overflowY !== "visible") {
        const c = a.getBoundingClientRect();
        box = { top: Math.max(box.top, c.top), left: Math.max(box.left, c.left),
                bottom: Math.min(box.bottom, c.bottom), right: Math.min(box.right, c.right) };
      }
    }
    return box;
  };
  const area = (b) => Math.max(0, b.right - b.left) * Math.max(0, b.bottom - b.top);
  const best = shots.map((el) => ({ el, box: visible(el) })).sort((x, y) => area(y.box) - area(x.box))[0];
  // a nav pinned to the top covers part of every screen
  let cover = 0;
  for (const el of document.querySelectorAll("body *")) {
    const pos = getComputedStyle(el).position;
    if (pos !== "fixed" && pos !== "sticky") continue;
    const r = el.getBoundingClientRect();
    if (r.top <= 1 && r.width >= innerWidth / 2 && r.height < innerHeight / 3) cover = Math.max(cover, r.bottom);
  }
  return { found: true, top: best.box.top, bottom: best.box.bottom, right: best.box.right,
           height: innerHeight, room: innerHeight - cover, width: innerWidth, panels: document.body.classList.contains("panels"),
           src: best.el.getAttribute("src") || best.el.getAttribute("data-src") };
}

// Runs in the page: what is hidden, and every video's addresses.
function mediaState() {
  const hidden = (el) => el.getClientRects().length === 0;
  const hiddenSrcs = [];
  for (const el of document.querySelectorAll("img, video")) {
    if (!hidden(el)) continue;
    for (const a of ["src", "poster"]) {
      const v = el.getAttribute(a);
      if (v && !v.startsWith("data:")) hiddenSrcs.push(new URL(v, location.href).href);
    }
  }
  const videos = [...document.querySelectorAll("video")].map((v) => ({
    src: v.getAttribute("src") || v.getAttribute("data-src"),
    poster: v.getAttribute("poster") || v.getAttribute("data-poster"),
    loop: v.hasAttribute("loop") }));
  return { hiddenSrcs, videos, hasSwitch: !!document.querySelector("[data-mode-switch]") };
}

const SIDE = [64, 36];

// A video's (or picture's) first or last frame as 64x36 grey pixels, or null if ffmpeg can't read it.
function grey(file, last) {
  const { spawnSync } = require("child_process");
  const args = ["-loglevel", "error", ...(last ? ["-sseof", "-0.5"] : []), "-i", file,
    ...(last ? [] : ["-frames:v", "1"]), "-vf", `scale=${SIDE[0]}:${SIDE[1]},format=gray`, "-f", "rawvideo", "-"];
  const r = spawnSync("ffmpeg", args, { maxBuffer: 64 * 1024 * 1024 });
  const n = SIDE[0] * SIDE[1];
  if (r.status !== 0 || !r.stdout || r.stdout.length < n) return null;
  return r.stdout.subarray(r.stdout.length - n);
}

const spread = (px) => {
  const mean = px.reduce((a, b) => a + b, 0) / px.length;
  return Math.sqrt(px.reduce((a, b) => a + (b - mean) ** 2, 0) / px.length);
};
const differ = (a, b) => a.reduce((t, v, i) => t + Math.abs(v - b[i]), 0) / a.length;

function hasFfmpeg() {
  return require("child_process").spawnSync("ffmpeg", ["-version"]).status === 0;
}

// A page's address as a file, writing a data: URI to a temporary file.
function asFile(ref, dir, tmp) {
  if (!ref) return null;
  if (ref.startsWith("data:")) {
    const m = /^data:[^;,]*(;base64)?,(.*)$/s.exec(ref);
    if (!m) return null;
    const f = path.join(tmp, `m${fs.readdirSync(tmp).length}`);
    fs.writeFileSync(f, m[1] ? Buffer.from(m[2], "base64") : decodeURIComponent(m[2]));
    return f;
  }
  return path.resolve(dir, ref.split(/[?#]/)[0]);
}

function checkMotion(videos, dir) {
  const short = (ref) => (ref && ref.startsWith("data:") ? ref.slice(0, 24) + "…" : ref);
  if (!videos.length) return [];
  if (!hasFfmpeg()) return [{ src: "(all)", ok: true, problems: [], notes: ["ffmpeg not found: motion not checked"] }];
  const tmp = fs.mkdtempSync(path.join(require("os").tmpdir(), "rexify-review-"));
  const seen = new Set(), out = [];
  try {
    for (const v of videos) {
      if (!v.src || seen.has(v.src)) continue;
      seen.add(v.src);
      const problems = [], notes = [];
      if (!v.poster) problems.push("has no poster: its space is empty until the video loads");
      const file = asFile(v.src, dir, tmp);
      const first = file && fs.existsSync(file) ? grey(file, false) : null;
      if (!first) notes.push("could not be read to check its frames");
      else {
        if (spread(first) < 2) problems.push("opens on an empty frame");
        const poster = v.poster ? asFile(v.poster, dir, tmp) : null;
        const still = poster && fs.existsSync(poster) ? grey(poster, false) : null;
        if (still && differ(still, first) > 30) {
          notes.push("the poster and the first frame differ: the picture jumps when it starts");
        }
        if (v.loop) {
          const last = grey(file, true);
          if (last && differ(first, last) > 30) notes.push("its last frame differs from its first: it jumps when it repeats");
        }
      }
      out.push({ src: short(v.src), ok: !problems.length, problems, notes });
    }
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
  return out;
}

async function main(argv) {
  const opts = parseArgs(argv);
  const file = path.resolve(opts.files[0]);
  const dir = path.dirname(file);
  fs.mkdirSync(opts.outDir, { recursive: true });
  const { chromium } = require("playwright");
  const browser = await chromium.launch();
  const report = { page: opts.files[0], ok: true, widths: [], switched: [], screens: [], weight: null, motion: [] };
  const rel = (url) => (url.startsWith("file://") ? path.relative(dir, decodeURIComponent(url.slice(7))) : url);
  let state = null;
  try {
    // what the first load fetches, and whether anything hidden is among it
    const [sw, sh] = opts.screens[0] || [1440, 900];
    const wp = await browser.newPage({ viewport: { width: sw, height: sh } });
    const asked = new Set();
    wp.on("request", (req) => { if (req.url().startsWith("file://")) asked.add(req.url().split(/[?#]/)[0]); });
    await wp.goto("file://" + file, { waitUntil: "load" });
    await wp.waitForTimeout(800);
    state = await wp.evaluate(mediaState);
    await wp.close();
    const files = [...asked].map(rel).filter((f) => !f.startsWith(".."));
    let bytes = 0;
    for (const url of asked) {
      try { bytes += fs.statSync(decodeURIComponent(url.slice(7))).size; } catch (_) { /* not a file */ }
    }
    const hiddenLoaded = [...new Set(state.hiddenSrcs.filter((u) => asked.has(u)).map(rel))];
    report.weight = { firstLoadBytes: bytes, budgetMB: opts.budget, files, hiddenLoaded,
                      ok: bytes <= opts.budget * 1024 * 1024 && !hiddenLoaded.length };

    const pass = async (width, flip) => {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      const scriptErrors = [];
      page.on("pageerror", (err) => scriptErrors.push(String(err.message || err).split("\n")[0]));
      await page.goto("file://" + file, { waitUntil: "load" });
      if (flip) {
        await page.evaluate(() => document.querySelector("[data-mode-switch]").click());
        await page.waitForTimeout(150);
      }
      const found = { ...(await page.evaluate(inspect, { width, laptop: LAPTOP, minText: MIN_TEXT })), scriptErrors };
      const screenshot = `review-${width}${flip ? "-switched" : ""}.png`;
      await page.screenshot({ path: path.join(opts.outDir, screenshot), fullPage: true });
      await page.close();
      const ok = !found.brokenImages.length && !found.missingAlt.length && found.overflow <= 1
        && !found.scriptErrors.length && !found.smallShots.length;
      return { width, mode: flip ? "switched" : "built", screenshot, ok, ...found };
    };
    for (const width of opts.widths) report.widths.push(await pass(width, false));
    if (state.hasSwitch) for (const width of opts.widths) report.switched.push(await pass(width, true));

    for (const [width, height] of opts.screens) {
      const page = await browser.newPage({ viewport: { width, height } });
      await page.goto("file://" + file, { waitUntil: "load" });
      await page.waitForTimeout(100);
      const fit = await page.evaluate(heroFit);
      const screenshot = `screen-${width}x${height}.png`;
      await page.screenshot({ path: path.join(opts.outDir, screenshot) });
      await page.close();
      const entry = { width, height, screenshot, ok: true, hero: "fits the first screen", notes: [] };
      if (!fit.found) {
        entry.hero = "no product shot in the hero";
      } else if (fit.top >= fit.height - 1) {
        entry.ok = false;
        entry.hero = "the product shot starts below the first screen";
      } else if (fit.bottom - fit.top > fit.room + 1) {
        // taller than the window below a pinned nav: it can never be seen whole
        entry.hero = `the product shot is taller than the window, so it is always cut `
          + `(${Math.round(fit.bottom - fit.top)}px in ${Math.round(fit.room)}px`
          + `${fit.room < fit.height ? ` below the pinned nav` : ""})`;
        if (fit.panels) entry.ok = false;
        else entry.notes.push(entry.hero);
      } else if (fit.bottom > fit.height + 1) {
        entry.hero = "starts on the first screen";
        entry.notes.push(`a scroll of ${Math.round(fit.bottom - fit.height)}px shows the rest of the product shot`);
      }
      report.screens.push(entry);
    }
  } finally {
    await browser.close();
  }
  report.motion = checkMotion(state ? state.videos : [], dir);
  report.ok = [...report.widths, ...report.switched, ...report.screens, ...report.motion].every((x) => x.ok)
    && report.weight.ok;
  fs.writeFileSync(path.join(opts.outDir, "review.json"), JSON.stringify(report, null, 2) + "\n");
  for (const w of [...report.widths, ...report.switched]) {
    const issues = [];
    if (w.brokenImages.length) issues.push(`${w.brokenImages.length} broken image(s): ${w.brokenImages.join(", ")}`);
    if (w.missingAlt.length) issues.push(`${w.missingAlt.length} image(s) without alt`);
    if (w.overflow > 1) issues.push(`${w.overflow}px wider than the window`);
    if (w.smallShots.length) {
      issues.push(`${w.smallShots.length} shot(s) with text under ${MIN_TEXT}px: `
        + w.smallShots.map((s) => `${s.src} (${s.text}px)`).join(", "));
    }
    if (w.scriptErrors.length) issues.push(`script error: ${w.scriptErrors.join("; ")}`);
    const label = w.mode === "switched" ? `${w.width}px, switched` : `${w.width}px`;
    console.log(`${label}: ${issues.length ? issues.join("; ") : "ok"} (${w.screenshot})`);
  }
  for (const s of report.screens) {
    console.log(`${s.width}x${s.height}: ${s.ok ? "ok" : "fails"}: ${s.hero} (${s.screenshot})`);
  }
  const w = report.weight;
  console.log(`weight: ${(w.firstLoadBytes / 1024 / 1024).toFixed(2)} MB on first load (budget ${w.budgetMB} MB)`
    + (w.firstLoadBytes > w.budgetMB * 1024 * 1024 ? ": over budget" : "")
    + (w.hiddenLoaded.length ? `; hidden but fetched: ${w.hiddenLoaded.join(", ")}` : ""));
  for (const m of report.motion) {
    const said = [...m.problems, ...m.notes];
    console.log(`motion ${m.src}: ${said.length ? said.join("; ") : "ok"}`);
  }
  return report.ok ? 0 : 1;
}

module.exports = { parseArgs };

if (require.main === module) {
  main(process.argv.slice(2)).then((code) => process.exit(code)).catch((err) => {
    console.error(`review.js: ${err.message || err}`);
    process.exit(2);
  });
}
