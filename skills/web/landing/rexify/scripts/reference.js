#!/usr/bin/env node
// Look at a reference page the user admires, for its feel only.
//
//   node reference.js URL --out-dir landing/reference [--widths 1440,390]
//
// Saves pictures of it (first-WIDTH.png: the first screen; full-WIDTH.png: the whole page) and
// NOTES.md, a page to fill in: what to borrow (pacing, contrast, scale, how pictures lead)
// and what never to take (its words, logos, pictures, icons or layout copied). It keeps no
// copy of the page's text or HTML. A page this machine cannot reach exits 1 and says how to
// allow it. --out-dir is required, so nothing lands where it is run.
"use strict";
const fs = require("fs");
const path = require("path");

function parseArgs(argv) {
  const opts = { widths: [1440, 390], url: null, outDir: null };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`${a} needs a value`);
      return argv[++i];
    };
    if (a === "--out-dir") opts.outDir = next();
    else if (a === "--widths") opts.widths = next().split(",").map(Number);
    else if (a.startsWith("--")) throw new Error(`unknown option ${a}`);
    else opts.url = a;
  }
  if (!opts.url || !/^(https?|file):\/\//.test(opts.url)) throw new Error("give the page's address, e.g. https://example.com");
  if (!opts.outDir) throw new Error("give --out-dir, e.g. landing/reference");
  if (!opts.widths.every((w) => w > 0)) throw new Error("--widths takes numbers, e.g. 1440,390");
  return opts;
}

const NOTES = (url, when, widths) => `# Reference: ${url}

Looked at on ${when}, at ${widths.join(" and ")} pixels wide (first-*.png, full-*.png).

## Borrow (the feel)

- Pacing: how much each screen says, and where it breathes.
- Contrast and colour: how dark or light, where the one accent goes.
- Scale: how big the headline is next to the product.
- Pictures: how the product leads, how it is framed, how it moves.
- What to borrow from this page, in your own words:
  -

## Never

- Its words, headlines or claims.
- Its logos, icons, pictures, screenshots or video.
- Its layout copied section by section, or its code.

The page you make shows this project, its own facts and its own pictures.
`;

async function main(argv) {
  const opts = parseArgs(argv);
  const { chromium } = require("playwright");
  const browser = await chromium.launch();
  try {
    let first = true;
    for (const width of opts.widths) {
      const page = await browser.newPage({ viewport: { width, height: width < 600 ? 844 : 900 } });
      try {
        await page.goto(opts.url, { waitUntil: "load", timeout: 30000 });
      } catch (err) {
        const host = (() => { try { return new URL(opts.url).host; } catch (_) { return opts.url; } })();
        throw new Error(`could not open ${opts.url} (${String(err.message || err).split("\n")[0]}). `
          + `If this machine limits outside access, allow ${host} in its network settings (an allowlist); `
          + "otherwise check the address.");
      }
      await page.waitForTimeout(800);
      if (first) { fs.mkdirSync(opts.outDir, { recursive: true }); first = false; }
      await page.screenshot({ path: path.join(opts.outDir, `first-${width}.png`) });
      await page.screenshot({ path: path.join(opts.outDir, `full-${width}.png`), fullPage: true });
      await page.close();
    }
  } finally {
    await browser.close();
  }
  const notes = path.join(opts.outDir, "NOTES.md");
  if (!fs.existsSync(notes)) {
    fs.writeFileSync(notes, NOTES(opts.url, new Date().toISOString().slice(0, 10), opts.widths));
  }
  console.log(`wrote ${opts.outDir}: ${opts.widths.map((w) => `first-${w}.png, full-${w}.png`).join(", ")}, NOTES.md`);
}

module.exports = { parseArgs };

if (require.main === module) {
  main(process.argv.slice(2)).catch((err) => {
    console.error(`reference.js: ${err.message || err}`);
    process.exit(1);
  });
}
