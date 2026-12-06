#!/usr/bin/env node
// Measure how far a mockup (the "twin") is from a real screenshot of the product.
//
//   node compare.js REFERENCE.png CANDIDATE.(png|html) [--threshold 0.02] [--diff diff.png]
//        [--tolerance 16] [--scale 1]
//
// An HTML candidate is rendered with Playwright at the reference's size (divided by --scale,
// for a 2x screenshot use --scale 2). A pixel counts as different when any channel differs
// by more than --tolerance (0-255). Prints one JSON line with "mismatch", the share of pixels
// that differ (0-1), and writes a diff image when asked: differing pixels in red over a dim
// copy of the reference. Exit code: 0 within the threshold, 1 over it, 2 on bad input
// (for example images of different sizes).
//
// Use it in a loop: edit the twin, compare, look at the diff, repeat until under the threshold.
"use strict";
const fs = require("fs");
const path = require("path");

function parseArgs(argv) {
  const opts = { threshold: 0.02, tolerance: 16, scale: 1, files: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`${a} needs a value`);
      return argv[++i];
    };
    if (a === "--threshold") opts.threshold = Number(next());
    else if (a === "--tolerance") opts.tolerance = Number(next());
    else if (a === "--scale") opts.scale = Number(next());
    else if (a === "--diff") opts.diff = next();
    else if (a.startsWith("--")) throw new Error(`unknown option ${a}`);
    else opts.files.push(a);
  }
  if (opts.files.length !== 2) throw new Error("give REFERENCE.png and CANDIDATE.(png|html)");
  for (const f of opts.files) if (!fs.existsSync(f)) throw new Error(`no such file: ${f}`);
  return opts;
}

function pngSize(buf) {
  if (buf.slice(0, 8).toString("hex") !== "89504e470d0a1a0a") throw new Error("reference must be a PNG");
  return [buf.readUInt32BE(16), buf.readUInt32BE(20)];
}

// Runs in the page: decode both images, count differing pixels, draw the diff.
async function measure({ a, b, tolerance, wantDiff }) {
  const load = (src) => new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error("could not decode an image"));
    img.src = src;
  });
  const [ia, ib] = await Promise.all([load(a), load(b)]);
  if (ia.naturalWidth !== ib.naturalWidth || ia.naturalHeight !== ib.naturalHeight) {
    return { sizeError: `size differs: reference ${ia.naturalWidth}x${ia.naturalHeight}, candidate ${ib.naturalWidth}x${ib.naturalHeight}` };
  }
  const w = ia.naturalWidth, h = ia.naturalHeight;
  const pixels = (img) => {
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    const ctx = c.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(img, 0, 0);
    return ctx.getImageData(0, 0, w, h);
  };
  const pa = pixels(ia), pb = pixels(ib);
  const out = new ImageData(w, h);
  let diff = 0;
  for (let i = 0; i < pa.data.length; i += 4) {
    const off = Math.abs(pa.data[i] - pb.data[i]) > tolerance
      || Math.abs(pa.data[i + 1] - pb.data[i + 1]) > tolerance
      || Math.abs(pa.data[i + 2] - pb.data[i + 2]) > tolerance;
    if (off) {
      diff++;
      out.data[i] = 255; out.data[i + 1] = 40; out.data[i + 2] = 40;
    } else {
      const g = (pa.data[i] + pa.data[i + 1] + pa.data[i + 2]) / 9;
      out.data[i] = out.data[i + 1] = out.data[i + 2] = g;
    }
    out.data[i + 3] = 255;
  }
  let diffUrl = null;
  if (wantDiff) {
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    c.getContext("2d").putImageData(out, 0, 0);
    diffUrl = c.toDataURL("image/png");
  }
  return { width: w, height: h, mismatch: diff / (w * h), diffUrl };
}

async function main(argv) {
  const opts = parseArgs(argv);
  const [refFile, candFile] = opts.files;
  const refBuf = fs.readFileSync(refFile);
  const [rw, rh] = pngSize(refBuf);
  const { chromium } = require("playwright");
  const browser = await chromium.launch();
  try {
    let candBuf;
    if (/\.html?$/i.test(candFile)) {
      const page = await browser.newPage({
        viewport: { width: Math.round(rw / opts.scale), height: Math.round(rh / opts.scale) },
        deviceScaleFactor: opts.scale,
      });
      await page.goto("file://" + path.resolve(candFile), { waitUntil: "load" });
      await page.evaluate(() => (document.fonts ? document.fonts.ready : null));
      candBuf = await page.screenshot({ type: "png" });
      await page.close();
    } else {
      candBuf = fs.readFileSync(candFile);
    }
    const page = await browser.newPage();
    const result = await page.evaluate(measure, {
      a: "data:image/png;base64," + refBuf.toString("base64"),
      b: "data:image/png;base64," + candBuf.toString("base64"),
      tolerance: opts.tolerance,
      wantDiff: Boolean(opts.diff),
    });
    if (result.sizeError) {
      console.error(`compare.js: ${result.sizeError}`);
      return 2;
    }
    if (opts.diff) {
      fs.writeFileSync(opts.diff, Buffer.from(result.diffUrl.split(",")[1], "base64"));
    }
    const mismatch = Math.round(result.mismatch * 1e6) / 1e6;
    console.log(JSON.stringify({
      reference: refFile, candidate: candFile, width: result.width, height: result.height,
      mismatch, threshold: opts.threshold, diff: opts.diff || null,
    }));
    return mismatch > opts.threshold ? 1 : 0;
  } finally {
    await browser.close();
  }
}

module.exports = { parseArgs, pngSize };

if (require.main === module) {
  main(process.argv.slice(2)).then((code) => process.exit(code)).catch((err) => {
    console.error(`compare.js: ${err.message || err}`);
    process.exit(2);
  });
}
