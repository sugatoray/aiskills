#!/usr/bin/env node
// Render mockup HTML files to PNG stills, or to looping MP4s from a virtual clock.
//
//   node render.js MOCKUP.html [MORE.html ...] [--out-dir DIR | --out FILE.png]
//        [--width W --height H] [--scale S] [--renderer playwright|sandom] [--log FILE]
//        [--cutout SELECTOR] [--at SECONDS] [--mode dark|light]
//   node render.js MOCKUP.html --loop --duration SECONDS [--fps 24] [--start SECONDS] [--out-dir DIR]
//
// With no --out or --out-dir, each output lands beside its mockup, never where this was run.
//
// Size: --width/--height, else the page's <meta name="rexify:size" content="WxH">, else 1600x1000.
// --scale 2 gives a 2x image (default 1).
//
// Renderer: Playwright (headless Chromium) is the default. --renderer sandom uses Sandom
// (npm "sandom", HTML/CSS to pixels on WebGPU, no browser) only when a GPU adapter is found;
// otherwise, or if Sandom fails, it falls back to Playwright and says so in the log line.
//
// --loop: the page must define window.setT(t), a pure function of t in seconds (no CSS
// animation, no timers). Each frame is set with setT(i / fps) and screenshot; ffmpeg joins
// them into NAME.mp4 (H.264, yuv420p, muted) and frame 0 is saved as NAME.poster.png.
//
// --cutout SELECTOR: a still of that one element on a transparent background, without
// its outer shadow (inset shadows stay), for the layered hero of `build_page.py --depth`.
// --start SECONDS: the moment frame 0 (and the poster) shows; frame i is setT(start + i / fps).
// Without it, the page's window.LOOP_START if it names one, else 0. A seamless loop can open
// anywhere: a hero loop opens on its finished picture, so the poster and the first frame
// agree and the stage is never empty when the page loads.
// --record FILE (or REXIFY_RECORD=FILE): add this render to a build script such as
// landing/build.sh (scripts/record.py), so the page can be made again exactly.
// --mode light: put class="light" on <html> before rendering (a still, a cutout or a loop), for
// a mockup's light colours (its :root.light tokens); render light versions beside the dark
// ones for a page with a dark/light switch. Default dark: the mockup as written.
// --at SECONDS: call window.setT(SECONDS) before a still, e.g. a terminal after it has typed.
//
// Every output prints one JSON line: {"file", "out", "renderer", "note"} (plus "cutout" when
// given); --log appends it to FILE.
// Needs Playwright with Chromium (require('playwright')), and ffmpeg for --loop.
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");

const RENDERERS = ["playwright", "sandom"];
const DEFAULT_SIZE = [1600, 1000];

function chooseRenderer({ requested = "playwright", gpu = false } = {}) {
  if (!RENDERERS.includes(requested)) {
    throw new Error(`unknown renderer "${requested}" (use ${RENDERERS.join(" or ")})`);
  }
  if (requested === "sandom" && !gpu) {
    return { renderer: "playwright", note: "Sandom asked for, but no GPU adapter was found; used Playwright" };
  }
  return { renderer: requested, note: "" };
}

async function detectGpu() {
  try {
    if (!globalThis.navigator || !globalThis.navigator.gpu) {
      const webgpu = await import("webgpu");
      Object.assign(globalThis, webgpu.globals);
      const gpu = webgpu.create([]);
      if (!globalThis.navigator) globalThis.navigator = {};
      globalThis.navigator.gpu = gpu;
    }
    const adapter = await globalThis.navigator.gpu.requestAdapter();
    return Boolean(adapter);
  } catch (_) {
    return false;
  }
}

function parseArgs(argv) {
  const opts = { files: [], renderer: "playwright", scale: 1, fps: 24, loop: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`${a} needs a value`);
      return argv[++i];
    };
    if (a === "--out-dir") opts.outDir = next();
    else if (a === "--out") opts.out = next();
    else if (a === "--width") opts.width = Number(next());
    else if (a === "--height") opts.height = Number(next());
    else if (a === "--scale") opts.scale = Number(next());
    else if (a === "--renderer") opts.renderer = next();
    else if (a === "--log") opts.log = next();
    else if (a === "--loop") opts.loop = true;
    else if (a === "--duration") opts.duration = Number(next());
    else if (a === "--fps") opts.fps = Number(next());
    else if (a === "--cutout") opts.cutout = next();
    else if (a === "--at") opts.at = Number(next());
    else if (a === "--start") opts.start = Number(next());
    else if (a === "--mode") opts.mode = next();
    else if (a === "--record") opts.record = next();
    else if (a === "-h" || a === "--help") opts.help = true;
    else if (a.startsWith("--")) throw new Error(`unknown option ${a}`);
    else opts.files.push(a);
  }
  if (opts.help) return opts;
  if (!opts.files.length) throw new Error("give at least one HTML file");
  if (opts.out && opts.files.length > 1) throw new Error("--out takes one input; use --out-dir for several");
  if (opts.loop && !(opts.duration > 0)) throw new Error("--loop needs --duration SECONDS");
  if (opts.loop && (opts.cutout || opts.at !== undefined)) throw new Error("--cutout and --at make stills; leave out --loop");
  if (opts.mode !== undefined && !["dark", "light"].includes(opts.mode)) throw new Error("--mode takes dark or light");
  if (opts.start !== undefined && !opts.loop) throw new Error("--start sets where a loop opens; use it with --loop");
  if (opts.start !== undefined && !(opts.start >= 0)) throw new Error("--start must be zero or more seconds");
  if (opts.at !== undefined && !(opts.at >= 0)) throw new Error("--at must be zero or more seconds");
  for (const k of ["width", "height", "scale", "fps"]) {
    if (opts[k] !== undefined && !(opts[k] > 0)) throw new Error(`--${k} must be a positive number`);
  }
  chooseRenderer({ requested: opts.renderer });
  return opts;
}

function sizeFromMeta(html) {
  const m = html.match(/<meta\s+name=["']rexify:size["']\s+content=["'](\d+)x(\d+)["']/i);
  return m ? [Number(m[1]), Number(m[2])] : null;
}

function targetSize(file, opts) {
  const meta = sizeFromMeta(fs.readFileSync(file, "utf8"));
  const [w, h] = meta || DEFAULT_SIZE;
  return [opts.width || w, opts.height || h];
}

function outputFor(file, opts, ext) {
  if (opts.out) return opts.out;
  const base = path.basename(file).replace(/\.html?$/i, "");
  return path.join(opts.outDir || path.dirname(file), base + ext);
}

function report(entry, opts) {
  (opts.outputs = opts.outputs || []).push(entry.out);
  if (entry.poster) opts.outputs.push(entry.poster);
  const line = JSON.stringify(entry);
  console.log(line);
  if (opts.log) fs.appendFileSync(opts.log, line + "\n");
}

async function openPage(browser, file, width, height, scale, mode) {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: scale });
  await page.goto("file://" + path.resolve(file), { waitUntil: "load" });
  if (mode === "light") await page.evaluate(() => document.documentElement.classList.add("light"));
  await page.evaluate(() => (document.fonts ? document.fonts.ready : null));
  return page;
}

async function renderSandom(file, out, width, height, scale) {
  // Experimental: Sandom's HTML-loading API is young; any error falls back to Playwright.
  await import("sandom/gpu");
  const { createSandomDOM, createRenderSurface } = await import("sandom");
  const { DOMParser } = await import("sandom/dom");
  const { encodeImage } = await import("sandom/output");
  const dom = createSandomDOM({ viewportW: width * scale, viewportH: height * scale });
  const parsed = new DOMParser().parseFromString(fs.readFileSync(file, "utf8"), "text/html");
  const root = dom.createElement("main");
  for (const node of Array.from(parsed.body.childNodes)) root.appendChild(node);
  const surface = createRenderSurface(root, { viewportWidth: width * scale, viewportHeight: height * scale });
  surface.stop();
  const frame = await surface.renderNow({ pixels: true });
  const png = await encodeImage(frame, { format: "png" });
  fs.writeFileSync(out, Buffer.from(png instanceof ArrayBuffer ? new Uint8Array(png) : png));
  await surface.shutdown();
}

// Runs in the page: clear the backgrounds and the element's outer shadows; false if no match.
function prepareCutout(selector) {
  const el = document.querySelector(selector);
  if (!el) return false;
  for (const node of [document.documentElement, document.body]) node.style.background = "transparent";
  const shadow = getComputedStyle(el).boxShadow;
  if (shadow && shadow !== "none") {
    const inset = shadow.split(/,(?![^(]*\))/).filter((s) => s.includes("inset"));
    el.style.boxShadow = inset.length ? inset.join(",") : "none";
  }
  return true;
}

async function setClock(page, file, t) {
  if (!(await page.evaluate(() => typeof window.setT === "function"))) {
    throw new Error(`${file}: --at needs window.setT(t) in the page`);
  }
  await page.evaluate((tt) => window.setT(tt), t);
}

async function renderStill(browser, file, opts, choice) {
  const [width, height] = targetSize(file, opts);
  const out = outputFor(file, opts, ".png");
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  let { renderer, note } = choice;
  if (renderer === "sandom" && (opts.cutout || opts.at !== undefined || opts.mode === "light")) {
    renderer = "playwright";
    note = "--cutout, --at and --mode light need a browser; used Playwright";
  }
  if (renderer === "sandom") {
    try {
      await renderSandom(file, out, width, height, opts.scale);
    } catch (err) {
      renderer = "playwright";
      note = `Sandom failed (${String(err.message || err).split("\n")[0]}); used Playwright`;
    }
  }
  if (renderer === "playwright") {
    const page = await openPage(await browser(), file, width, height, opts.scale, opts.mode);
    try {
      if (opts.at !== undefined) await setClock(page, file, opts.at);
      if (opts.cutout) {
        if (!(await page.evaluate(prepareCutout, opts.cutout))) {
          throw new Error(`${file}: no element matches --cutout ${opts.cutout}`);
        }
        await page.locator(opts.cutout).first().screenshot({ path: out, type: "png", omitBackground: true });
      } else {
        await page.screenshot({ path: out, type: "png" });
      }
    } finally {
      await page.close();
    }
  }
  report(opts.cutout ? { file, out, renderer, note, cutout: opts.cutout } : { file, out, renderer, note }, opts);
}

async function renderLoop(browser, file, opts) {
  const [width, height] = targetSize(file, opts);
  const out = outputFor(file, opts, ".mp4");
  const poster = out.replace(/\.mp4$/i, "") + ".poster.png";
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  const page = await openPage(await browser(), file, width, height, opts.scale, opts.mode);
  if (!(await page.evaluate(() => typeof window.setT === "function"))) {
    await page.close();
    throw new Error(`${file}: --loop needs window.setT(t) in the page (a pure function of t, in seconds)`);
  }
  const frames = Math.round(opts.duration * opts.fps);
  const start = opts.start !== undefined ? opts.start
    : Number(await page.evaluate(() => (typeof window.LOOP_START === "number" ? window.LOOP_START : 0))) || 0;
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "rexify-loop-"));
  try {
    for (let i = 0; i < frames; i++) {
      const t = start + i / opts.fps;
      await page.evaluate((tt) => window.setT(tt), t);
      const shot = path.join(tmp, `f${String(i).padStart(5, "0")}.png`);
      await page.screenshot({ path: shot, type: "png" });
      if (i === 0) fs.copyFileSync(shot, poster);
    }
    await page.close();
    const r = spawnSync("ffmpeg", [
      "-y", "-loglevel", "error", "-framerate", String(opts.fps), "-i", path.join(tmp, "f%05d.png"),
      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
      "-movflags", "+faststart", "-an", out,
    ], { encoding: "utf8" });
    if (r.error) throw new Error(`ffmpeg is needed for --loop (${r.error.message})`);
    if (r.status !== 0) throw new Error(`ffmpeg failed: ${r.stderr}`);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
  report({ file, out, poster, renderer: "playwright", note: `${frames} frames at ${opts.fps} fps` + (start ? `, from ${start}s` : "") }, opts);
}

async function main(argv) {
  const opts = parseArgs(argv);
  if (opts.help) {
    const lines = fs.readFileSync(__filename, "utf8").split("\n").slice(1);
    console.log(lines.slice(0, lines.findIndex((l) => !l.startsWith("//"))).map((l) => l.replace(/^\/\/ ?/, "")).join("\n"));
    return;
  }
  for (const f of opts.files) if (!fs.existsSync(f)) throw new Error(`no such file: ${f}`);
  const gpu = opts.renderer === "sandom" ? await detectGpu() : false;
  const choice = chooseRenderer({ requested: opts.renderer, gpu });
  let instance = null;
  const browser = async () => {
    if (!instance) instance = await require("playwright").chromium.launch();
    return instance;
  };
  try {
    for (const file of opts.files) {
      if (opts.loop) await renderLoop(browser, file, opts);
      else await renderStill(browser, file, opts, choice);
    }
  } finally {
    if (instance) await instance.close();
  }
  const rec = opts.record || process.env.REXIFY_RECORD;
  if (rec && opts.outputs && opts.outputs.length) recordStep(rec, argv, opts.outputs);
}

// Add this run to the build script (scripts/record.py writes the same format for every step).
function recordStep(file, argv, outputs) {
  const args = [];
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--record") { i++; continue; }
    args.push(argv[i]);
  }
  const r = require("child_process").spawnSync("python3",
    [path.join(__dirname, "record.py"), file, "node", "render.js", ...outputs, "--", ...args], { encoding: "utf8" });
  if (r.status !== 0) throw new Error(`could not record to ${file}: ${r.stderr || r.error}`);
}

module.exports = { chooseRenderer, detectGpu, parseArgs, sizeFromMeta, RENDERERS };

if (require.main === module) {
  main(process.argv.slice(2)).catch((err) => {
    console.error(`render.js: ${err.message || err}`);
    process.exit(1);
  });
}
