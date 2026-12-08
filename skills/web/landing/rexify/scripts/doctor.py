#!/usr/bin/env python3
"""Check the tools before any work starts, and say plainly what each is for, what is skipped
without it and how to get it. Reference pages are checked too: a page this machine cannot
reach is found now, not half way through.

    python3 scripts/doctor.py [--ref URL ...] [--answers landing/answers.json] [--json] [--strict]

--answers reads the reference pages the user named in the interview. --strict exits 1 when
something the work needs (Python 3.11+, Node, Playwright with Chromium) is missing.
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request


def item(name, ok, required, what, without, fix, detail=""):
    return {"name": name, "ok": bool(ok), "required": required, "what": what,
            "without": "" if ok else without, "fix": "" if ok else fix, "detail": detail}


def check(path=None):
    """Every tool, as {name, ok, required, what, without, fix, detail}."""
    py = sys.version_info
    node = shutil.which("node", path=path)
    playwright, detail = False, ""
    if node:
        r = subprocess.run([node, "-e", "const p=require('playwright');"
                            "console.log(require('fs').existsSync(p.chromium.executablePath()))"],
                           capture_output=True, text=True)
        playwright = r.returncode == 0 and r.stdout.strip() == "true"
        detail = "" if playwright else (r.stderr.strip().splitlines() or ["Chromium not installed"])[-1][:160]
    return [
        item("Python", py >= (3, 11), True, "reads the repo, builds and lints the page",
             "nothing can be built", "install Python 3.11 or later", f"{py.major}.{py.minor}"),
        item("Node", node, True, "runs the renderer and the review",
             "no images are rendered and the page is not reviewed",
             "install Node 18 or later (nodejs.org)", node or ""),
        item("Playwright", playwright, True, "a headless Chromium that renders the mockups and screenshots the page",
             "no images are rendered and the page is not reviewed",
             "npm install playwright && npx playwright install chromium", detail),
        item("ffmpeg", shutil.which("ffmpeg", path=path), False, "joins frames into looping videos and checks motion",
             "no loops: the page uses stills, and motion is not checked",
             "install ffmpeg (apt install ffmpeg, brew install ffmpeg)"),
        item("Pillow", importlib.util.find_spec("PIL") is not None, False,
             "WebP for one-file pages, side-by-side comparisons and contact sheets",
             "one-file pages keep PNGs (larger), and rounds and choices cannot be laid side by side",
             "pip install pillow"),
    ]


def check_url(url, timeout=8):
    """Can this machine reach a reference page?"""
    host = urllib.parse.urlparse(url).hostname or url
    fix = (f"If this machine limits outside access, allow {host} in its network settings "
           "(an allowlist); otherwise check the address.")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "rexify-doctor"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            ok = r.status < 400
            return item(f"reference {url}", ok, False, "a page whose look the user admires",
                        "it cannot be looked at", fix, f"HTTP {r.status}")
    except urllib.error.HTTPError as e:
        return item(f"reference {url}", False, False, "a page whose look the user admires",
                    "it cannot be looked at", fix, f"HTTP {e.code}")
    except Exception as e:  # unreachable, refused, timed out, blocked
        return item(f"reference {url}", False, False, "a page whose look the user admires",
                    "it cannot be looked at", fix, str(getattr(e, "reason", e))[:160])


def references_from(answers):
    with open(answers, encoding="utf-8") as f:
        doc = json.load(f)
    for q in doc.get("questions", []):
        if q.get("key") == "references":
            value = (q.get("answer") or "").strip()
            if value and value.lower() != "none":
                return [u for u in value.replace(",", " ").split() if u.startswith(("http://", "https://"))]
    return []


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--ref", action="append", default=[], help="a reference page to check (repeatable)")
    p.add_argument("--answers", help="landing/answers.json: check the reference pages named there")
    p.add_argument("--json", action="store_true")
    p.add_argument("--strict", action="store_true", help="exit 1 when a needed tool is missing")
    a = p.parse_args(argv)
    refs = list(a.ref) + (references_from(a.answers) if a.answers else [])
    found = check() + [check_url(u) for u in refs]
    if a.json:
        print(json.dumps(found, indent=2))
    else:
        for c in found:
            state = "ok" if c["ok"] else ("missing" if c["required"] else "missing (optional)")
            print(f"{c['name']}: {state}{' - ' + c['detail'] if c['detail'] else ''}")
            print(f"   for: {c['what']}")
            if not c["ok"]:
                print(f"   without it: {c['without']}")
                print(f"   fix: {c['fix']}")
    needed = [c for c in found if c["required"] and not c["ok"]]
    return 1 if (a.strict and needed) else 0


if __name__ == "__main__":
    sys.exit(main())
