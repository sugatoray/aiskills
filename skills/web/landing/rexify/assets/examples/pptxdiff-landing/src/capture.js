#!/usr/bin/env node
// Photograph the real pptxdiff app, with its built-in sample deck, for the landing page.
//
//   node capture.js --repo PPTXDIFF_CHECKOUT --out-dir LANDING --angle ANGLE.html [--dry-run]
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
//   img/pairs.png, img/pairs-light.png          the all-pairs view at a low angle (ANGLE.html,
//   video/pairs.mp4, video/pairs-light.mp4      the camera): the camera glides in and settles,
//                                               then slides are approved one by one in the real
//                                               app; the still is the settled, unapproved view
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
const APPROVALS = 4;  // slide pairs approved in turn in the all-pairs loop, top to bottom
const NARROW = 820;   // the all-pairs view's window width: narrower rows, the same text size
const FPS = 30;       // the glide's frame rate
const LAST = 2.4;     // seconds the last approval is held before the loop fades out
const BACK = 0.8;     // seconds of the cross-fade from the last approval back to the glide's start

function parseArgs(argv) {
  const o = { repo: null, outDir: null, angle: null, dry: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--repo") o.repo = argv[++i];
    else if (a === "--out-dir") o.outDir = argv[++i];
    else if (a === "--angle") o.angle = argv[++i];
    else if (a === "--dry-run") o.dry = true;
    else throw new Error(`unknown option ${a}`);
  }
  if (!o.outDir) throw new Error("give --out-dir LANDING");
  if (!o.dry && !o.repo) throw new Error("give --repo, a checkout of github.com/sugatoray/pptxdiff");
  if (!o.dry && !o.angle) throw new Error("give --angle, the angle mockup (src/mockups/angle.html)");
  return o;
}

const OUTPUTS = [];
for (const sfx of ["", "-light"]) {
  OUTPUTS.push(`img/slides${sfx}.png`, `video/slides${sfx}.mp4`, `img/diffs${sfx}.png`, `img/pairs${sfx}.png`, `video/pairs${sfx}.mp4`);
}

async function open(browser, root, width = 1440) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 }, deviceScaleFactor: SCALE });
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

}

// The all-pairs view, collapsed, in a narrower window: one still before any decision, then
// one after each slide pair is approved, every one laid on the angle mockup's plane. The
// camera glides in over the first still before it settles.
async function angled(browser, root, angle, land, sfx, work) {
  const page = await open(browser, root, NARROW);
  if (!sfx) {
    await page.getByRole("button", { name: /^Dark mode$/ }).click();
    await page.waitForTimeout(1200);
  }
  await page.getByRole("button", { name: /^All pairs/ }).click();
  await page.waitForTimeout(1200);
  await page.getByText(/^Collapse all$/).first().click();
  await page.waitForTimeout(800);
  const clip = await page.evaluate(() => {
    // from the filters to the bottom of the last slide pair's card
    const show = [...document.querySelectorAll("body *")].find((x) => x.children.length === 0 && x.textContent.trim() === "Show:");
    const cards = [...document.querySelectorAll("body *")].filter((x) => x.children.length === 0 && /^Slide \d/.test(x.textContent.trim()))
      .map((x) => { while (x && getComputedStyle(x).borderTopWidth === "0px") x = x.parentElement; return x; }).filter(Boolean);
    if (!show || cards.length < 6) return null;
    const r = show.parentElement.getBoundingClientRect();
    const bottom = Math.max(...cards.map((c) => c.getBoundingClientRect().bottom));
    return { x: r.x - 24, y: r.y + scrollY - 24, width: r.width + 48, height: bottom - r.y + 48 };
  });
  if (!clip) throw new Error("could not find the all-pairs view; has the app changed?");
  const approve = page.locator("button", { hasText: /^✓ Approve$/ });
  if ((await approve.count()) < APPROVALS) throw new Error("could not find the slide pairs' Approve buttons");
  const flat = [];
  for (let i = 0; i <= APPROVALS; i++) {
    if (i) { await approve.nth(i - 1).click(); await page.waitForTimeout(500); }
    flat.push(path.join(work, `pairs${sfx}-flat-${i}.png`));
    await shot(page, flat[i], clip);
  }
  await page.context().close();

  // the camera: first the glide over the unapproved view, then each still at the locked pose
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 700 }, deviceScaleFactor: SCALE });
  const cam = await ctx.newPage();
  await cam.goto("file://" + path.resolve(angle));
  if (sfx) await cam.evaluate(() => document.documentElement.classList.add("light"));
  await cam.evaluate((url) => window.setShot(url), "file://" + flat[0]);
  const seconds = await cam.evaluate(() => window.LOOP_SECONDS);
  const glideDir = path.join(work, `glide${sfx}`);
  fs.mkdirSync(glideDir, { recursive: true });
  for (let i = 0; i <= Math.round(seconds * FPS); i++) {
    await cam.evaluate((t) => window.setT(t), i / FPS);
    await cam.screenshot({ path: path.join(glideDir, `${String(i).padStart(4, "0")}.png`) });
  }
  await cam.evaluate((t) => window.setT(t), seconds);
  const frames = [];
  for (const [i, f] of flat.entries()) {
    await cam.evaluate((url) => window.setShot(url), "file://" + f);
    await cam.waitForTimeout(200);
    frames.push(path.join(work, `pairs${sfx}-${i}.png`));
    await cam.screenshot({ path: frames[i] });
  }
  await ctx.close();
  // the still is the loop's first frame, at the video's own size
  execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-i", frames[0], "-vf", "scale=1600:-2:flags=lanczos",
    path.join(land, `img/pairs${sfx}.png`)]);
  glide(glideDir, frames, path.join(land, `video/pairs${sfx}.mp4`));
}

// The glide, then the stills cross-faded in turn, the last one held and then cross-faded back
// into the glide's first frame, so the loop starts over without a jump or an empty frame.
function glide(glideDir, stills, out) {
  const clip = path.join(glideDir, "glide.mp4");
  execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-framerate", String(FPS), "-i", path.join(glideDir, "%04d.png"),
    "-vf", "scale=1600:-2:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-crf", "16", clip]);
  const glideSeconds = Number(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip]));
  const inputs = stills.concat([path.join(glideDir, "0000.png")]);
  const args = ["-loglevel", "error", "-y", "-i", clip];
  inputs.forEach((f, i) => {
    const held = i === stills.length - 1 ? LAST + BACK : i === stills.length ? BACK : HOLD + FADE;
    args.push("-loop", "1", "-t", String(held), "-i", f);
  });
  let chain = "[1:v]", graph = "";
  for (let i = 1; i < inputs.length; i++) {
    const back = i === inputs.length - 1;
    const offset = back ? HOLD * (i - 1) + LAST : HOLD * i;
    graph += `${chain}[${i + 1}:v]xfade=transition=fade:duration=${back ? BACK : FADE}:offset=${offset.toFixed(2)}[x${i}];`;
    chain = `[x${i}]`;
  }
  graph += `${chain}scale=1600:-2:flags=lanczos,fps=${FPS},format=yuv420p[w];[0:v]fps=${FPS},format=yuv420p[g];` +
    "[g][w]concat=n=2:v=1,format=yuv420p[v]";
  execFileSync("ffmpeg", args.concat(["-filter_complex", graph, "-map", "[v]",
    "-c:v", "libx264", "-crf", "28", "-preset", "slow", "-movflags", "+faststart", "-an", out]));
  return glideSeconds;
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
    await page.context().close();
    await angled(browser, root, o.angle, land, "-light", work);
    await angled(browser, root, o.angle, land, "", work);
  } finally {
    await browser.close();
    fs.rmSync(work, { recursive: true, force: true });
  }
  OUTPUTS.forEach((f) => console.log(f));
}

if (require.main === module) {
  main(process.argv.slice(2)).catch((e) => { console.error(`capture.js: ${e.message || e}`); process.exit(1); });
}
