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
"use strict";
const fs = require("fs");
const path = require("path");

function parseArgs(argv) {
  const opts = { outDir: null, widths: [1440, 1280, 1024, 390], files: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`${a} needs a value`);
      return argv[++i];
    };
    if (a === "--out-dir") opts.outDir = next();
    else if (a === "--widths") opts.widths = next().split(",").map(Number);
    else if (a.startsWith("--")) throw new Error(`unknown option ${a}`);
    else opts.files.push(a);
  }
  if (opts.files.length !== 1) throw new Error("give the page's index.html");
  if (!fs.existsSync(opts.files[0])) throw new Error(`no such file: ${opts.files[0]}`);
  if (!opts.widths.every((w) => w > 0)) throw new Error("--widths takes numbers, e.g. 1440,1024,390");
  if (!opts.outDir) opts.outDir = path.join(path.dirname(path.resolve(opts.files[0])), "review");
  return opts;
}

// Runs in the page.
const MIN_TEXT = 11;
const LAPTOP = 1280;

async function inspect({ width, laptop, minText }) {
  for (const img of document.images) img.loading = "eager";
  await Promise.all(Array.from(document.images).map((img) => (img.complete ? null : new Promise((r) => {
    img.addEventListener("load", r, { once: true });
    img.addEventListener("error", r, { once: true });
  }))));
  const brokenImages = Array.from(document.images)
    .filter((img) => img.complete && img.naturalWidth === 0)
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

async function main(argv) {
  const opts = parseArgs(argv);
  const file = path.resolve(opts.files[0]);
  fs.mkdirSync(opts.outDir, { recursive: true });
  const { chromium } = require("playwright");
  const browser = await chromium.launch();
  const report = { page: opts.files[0], ok: true, widths: [] };
  try {
    for (const width of opts.widths) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      const scriptErrors = [];
      page.on("pageerror", (err) => scriptErrors.push(String(err.message || err).split("\n")[0]));
      await page.goto("file://" + file, { waitUntil: "load" });
      const found = { ...(await page.evaluate(inspect, { width, laptop: LAPTOP, minText: MIN_TEXT })), scriptErrors };
      const screenshot = `review-${width}.png`;
      await page.screenshot({ path: path.join(opts.outDir, screenshot), fullPage: true });
      await page.close();
      const ok = !found.brokenImages.length && !found.missingAlt.length && found.overflow <= 1
        && !found.scriptErrors.length && !found.smallShots.length;
      report.widths.push({ width, screenshot, ok, ...found });
      if (!ok) report.ok = false;
    }
  } finally {
    await browser.close();
  }
  fs.writeFileSync(path.join(opts.outDir, "review.json"), JSON.stringify(report, null, 2) + "\n");
  for (const w of report.widths) {
    const issues = [];
    if (w.brokenImages.length) issues.push(`${w.brokenImages.length} broken image(s): ${w.brokenImages.join(", ")}`);
    if (w.missingAlt.length) issues.push(`${w.missingAlt.length} image(s) without alt`);
    if (w.overflow > 1) issues.push(`${w.overflow}px wider than the window`);
    if (w.smallShots.length) {
      issues.push(`${w.smallShots.length} shot(s) with text under ${MIN_TEXT}px: `
        + w.smallShots.map((s) => `${s.src} (${s.text}px)`).join(", "));
    }
    if (w.scriptErrors.length) issues.push(`script error: ${w.scriptErrors.join("; ")}`);
    console.log(`${w.width}px: ${issues.length ? issues.join("; ") : "ok"} (${w.screenshot})`);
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
