#!/usr/bin/env node
// Photograph the real pptxdiff app, with its built-in sample deck, for the landing page.
//
//   node capture.js --repo PPTXDIFF_CHECKOUT --out-dir LANDING [--dry-run]
//
// The app is served from the checkout's src/pptxdiff/ through Playwright's request routing
// (no port, no server; anything else on the network is refused), so these are the app's
// own screens, not mockups. Each shot is taken in the app's light mode and again after its
// own "Dark mode" button. Writes, under LANDING:
//
//   img/slides.png, img/slides-light.png        the before/after slide pair (hero poster)
//   video/slides.mp4, video/slides-light.mp4    rows of the differences list clicked in turn,
//                                               each highlighting its element on both slides
//   img/diffs.png, img/diffs-light.png          the top of the differences list
//   img/pairs.png, img/pairs-light.png          the all-pairs view, collapsed: every slide
//                                               pair with its status, window-wide
//
// Needs Node with Playwright and Chromium, and ffmpeg for the videos. --dry-run lists the
// files and stops.
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");

const ORIGIN = "http://pptxdiff.local";
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css",
  ".json": "application/json", ".woff2": "font/woff2", ".png": "image/png", ".svg": "image/svg+xml" };
const SCALE = 2;
const HOLD = 1.7;   // seconds each highlight is held
const FADE = 0.35;  // seconds between them
// rows of the sample's first slide pair to click, top to bottom: title font, subtitle text,
// body text, the removed draft note, the added note
const ROWS = [0, 3, 4, 5, 8];

function parseArgs(argv) {
  const o = { repo: null, outDir: null, dry: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--repo") o.repo = argv[++i];
    else if (a === "--out-dir") o.outDir = argv[++i];
    else if (a === "--dry-run") o.dry = true;
    else throw new Error(`unknown option ${a}`);
  }
  if (!o.outDir) throw new Error("give --out-dir LANDING");
  if (!o.dry && !o.repo) throw new Error("give --repo, a checkout of github.com/sugatoray/pptxdiff");
  return o;
}

const OUTPUTS = [];
for (const sfx of ["", "-light"]) {
  OUTPUTS.push(`img/slides${sfx}.png`, `video/slides${sfx}.mp4`, `img/diffs${sfx}.png`, `img/pairs${sfx}.png`);
}

async function open(browser, root) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: SCALE });
  await ctx.route(`${ORIGIN}/**`, (route) => {
    const rel = decodeURIComponent(new URL(route.request().url()).pathname).replace(/^\/+/, "") || "index.html";
    const file = path.resolve(root, rel);
    if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) return route.fulfill({ status: 404, body: "" });
    return route.fulfill({ status: 200, body: fs.readFileSync(file),
      contentType: TYPES[path.extname(file)] || "application/octet-stream" });
  });
  await ctx.route((url) => !url.href.startsWith(ORIGIN), (route) => route.abort());
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto(`${ORIGIN}/index.html`);
  await page.getByText(/^rendered$/i).first().waitFor({ timeout: 60000 });
  await page.waitForTimeout(1500);
  if (errors.length) throw new Error(`the app reported errors: ${errors.join("; ")}`);
  return page;
}

// The page box of an element found by its text: up `levels` parents from the first leaf
// whose text matches. Fails loudly if the app's layout has changed.
async function box(page, source, levels) {
  const r = await page.evaluate(([src, n]) => {
    const re = new RegExp(src, "i");
    let e = [...document.querySelectorAll("body *")].find((x) => re.test(x.textContent.trim())
      && [...x.children].every((c) => !re.test(c.textContent.trim())));
    if (!e) return null;
    while (n-- && e) e = e.parentElement;
    const b = e.getBoundingClientRect();
    return { x: b.x + scrollX, y: b.y + scrollY, width: b.width, height: b.height };
  }, [source, levels]);
  if (!r) throw new Error(`could not find /${source}/ in the app; has its layout changed?`);
  return r;
}

// Mark each row of the differences list (data-capture-row="N") and return their page boxes.
async function tagRows(page) {
  const rows = await page.evaluate(() => {
    let e = [...document.querySelectorAll("body *")].find((x) => x.children.length === 0
      && x.textContent.trim() === "Click a row to highlight it on both slides");
    while (e && !(e.nextElementSibling && e.nextElementSibling.children.length >= 5)) e = e.parentElement;
    if (!e) return null;
    return [...e.nextElementSibling.children].map((row, i) => {
      row.setAttribute("data-capture-row", String(i));
      const b = row.getBoundingClientRect();
      return { x: b.x + scrollX, y: b.y + scrollY, width: b.width, height: b.height };
    });
  });
  if (!rows || rows.length < 9) throw new Error("could not find the differences list; has the app changed?");
  return rows;
}

const shot = (page, file, clip) => page.screenshot({ path: file, fullPage: true, clip });

async function capture(page, land, sfx, work) {
  // the slide pair: from the BEFORE/AFTER bar to the bottom of the slides
  const pair = await box(page, "^RENDERED$", 4);
  await shot(page, path.join(land, `img/slides${sfx}.png`), pair);

  // the loop: no row, then each row in turn, then back to the first frame
  const rows = await tagRows(page);
  const frames = [path.join(work, `frame${sfx}-0.png`)];
  fs.copyFileSync(path.join(land, `img/slides${sfx}.png`), frames[0]);
  for (const [i, n] of ROWS.entries()) {
    await page.locator(`[data-capture-row="${n}"]`).click({ position: { x: 260, y: 20 } });
    await page.waitForTimeout(500);
    frames.push(path.join(work, `frame${sfx}-${i + 1}.png`));
    await shot(page, frames[frames.length - 1], pair);
  }
  frames.push(frames[0]);
  loop(frames, path.join(land, `video/slides${sfx}.mp4`));

  // the differences list: its title, how to use it and the first four rows, left part
  const list = await box(page, "^Click a row to highlight it on both slides$", 2);
  const bottom = rows[3].y + rows[3].height;
  await shot(page, path.join(land, `img/diffs${sfx}.png`), { x: list.x, y: list.y, width: 680, height: bottom - list.y });

  // all pairs, collapsed: the filters and one line per slide pair with its status
  await page.getByRole("button", { name: /^All pairs/ }).click();
  await page.waitForTimeout(1200);
  await page.getByText(/^Collapse all$/).first().click();
  await page.waitForTimeout(800);
  const pairs = await page.evaluate(() => {
    // one line per slide pair, across the whole window: a full-bleed panel shows it whole
    const cards = [...document.querySelectorAll("body *")].filter((x) => x.children.length === 0 && /^Slide \d/.test(x.textContent.trim()))
      .map((x) => { while (x && getComputedStyle(x).borderTopWidth === "0px") x = x.parentElement; return x; }).filter(Boolean);
    if (!cards.length) return null;
    const top = Math.min(...cards.map((c) => c.getBoundingClientRect().top));
    const bottom = Math.max(...cards.map((c) => c.getBoundingClientRect().bottom));
    return { x: 0, y: top + scrollY - 10, width: innerWidth, height: bottom - top + 20, n: cards.length };
  });
  if (!pairs || pairs.n < 6) throw new Error("could not find the all-pairs view; has the app changed?");
  delete pairs.n;
  await shot(page, path.join(land, `img/pairs${sfx}.png`), pairs);
  await page.getByRole("button", { name: /^Single pair$/ }).click();
  await page.waitForTimeout(800);
}

// Join stills into a loop that cross-fades from each to the next and ends on its first.
function loop(frames, out) {
  const args = ["-loglevel", "error", "-y"];
  for (const f of frames) args.push("-loop", "1", "-t", String(HOLD + FADE), "-i", f);
  let chain = "", last = "[0:v]";
  for (let i = 1; i < frames.length; i++) {
    const tag = i === frames.length - 1 ? "[v]" : `[x${i}]`;
    chain += `${last}[${i}:v]xfade=transition=fade:duration=${FADE}:offset=${(HOLD * i).toFixed(2)}${tag};`;
    last = tag;
  }
  chain += "[v]scale=1600:-2:flags=lanczos,format=yuv420p,fps=24[out]";
  args.push("-filter_complex", chain, "-map", "[out]", "-t", String(HOLD * (frames.length - 1)),
    "-c:v", "libx264", "-crf", "24", "-preset", "slow", "-movflags", "+faststart", "-an", out);
  execFileSync("ffmpeg", args);
}

async function main(argv) {
  const o = parseArgs(argv);
  if (o.dry) { OUTPUTS.forEach((f) => console.log(f)); return; }
  const root = path.resolve(o.repo, "src", "pptxdiff");
  if (!fs.existsSync(path.join(root, "index.html"))) throw new Error(`${root}/index.html not found`);
  const land = path.resolve(o.outDir);
  for (const d of ["img", "video"]) fs.mkdirSync(path.join(land, d), { recursive: true });
  const work = fs.mkdtempSync(path.join(os.tmpdir(), "pptxdiff-frames-"));
  const { chromium } = require("playwright");
  const browser = await chromium.launch();
  try {
    // a fresh context for each mode: the app remembers highlights and folds between visits
    let page = await open(browser, root);
    await capture(page, land, "-light", work);        // the app opens light
    await page.context().close();
    page = await open(browser, root);
    await page.getByRole("button", { name: /^Dark mode$/ }).click();
    await page.waitForTimeout(1200);
    await capture(page, land, "", work);              // the page's default is dark
  } finally {
    await browser.close();
    fs.rmSync(work, { recursive: true, force: true });
  }
  OUTPUTS.forEach((f) => console.log(f));
}

if (require.main === module) {
  main(process.argv.slice(2)).catch((e) => { console.error(`capture.js: ${e.message || e}`); process.exit(1); });
}
