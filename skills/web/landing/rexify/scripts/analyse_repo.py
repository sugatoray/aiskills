#!/usr/bin/env python3
"""Collect facts about a repository for its landing page.

Usage:
    python3 analyse_repo.py REPO [--out facts.json]

Reads manifests (package.json, pyproject.toml, Cargo.toml, go.mod), the README,
CI workflows and image files, and prints a JSON object. Every fact carries the
file it came from (`source`, relative to REPO), so the page can make no claim
the repository does not back. Standard library only; reads, never writes the repo.

Shape (see references/facts-schema.md):
    {"name": {"value": "...", "source": "package.json"}, ...,
     "install": [{"value": "...", "source": "..."}], ...}
"""
import argparse
import json
import os
import re
import sys

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", ".next", ".tox", "vendor"}
IMAGE_DIRS = ("docs", "doc", "assets", "images", "img", "screenshots", "media", ".github")
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
LIST_KEYS = ("install", "commands", "aliases", "code_examples", "platforms", "languages", "screenshots",
             "mobile", "ui")
# what a dependency says the project shows: a phone app, or screens of its own
MOBILE_DEPS = ("react-native", "expo", "@capacitor/core", "@ionic/core", "nativescript")
PLACEHOLDERS = ("Add your description here",)  # what `uv init` writes
SCREEN_SHOT = re.compile(r"(screen|shot|demo|preview|[-_]view)")
UI_DEPS = ("react", "vue", "svelte", "electron", "@tauri-apps/api", "next", "@angular/core", "solid-js", "preact")
SINGLE_KEYS = ("name", "description", "license", "repository", "homepage", "readme_title", "readme_intro")
OS_NAMES = (("ubuntu", "Linux"), ("linux", "Linux"), ("macos", "macOS"), ("darwin", "macOS"),
            ("windows", "Windows"), ("freebsd", "FreeBSD"))
LANGUAGE_FILES = (("package.json", "JavaScript"), ("tsconfig.json", "TypeScript"), ("pyproject.toml", "Python"),
                  ("setup.py", "Python"), ("Cargo.toml", "Rust"), ("go.mod", "Go"), ("Gemfile", "Ruby"),
                  ("pom.xml", "Java"), ("build.gradle", "Java"), ("Package.swift", "Swift"), ("build.zig", "Zig"))
SHELL_FENCES = {"bash", "sh", "shell", "console", "zsh", "terminal", "powershell", "ps1", "cmd"}


def fact(value, source):
    return {"value": value, "source": source}


def read_text(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def read_toml(path):
    text = read_text(path)
    if text is None or tomllib is None:
        return None
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return None


def add(facts, key, value, source):
    if not value:
        return
    if key in LIST_KEYS:
        if value not in [e["value"] for e in facts[key]]:
            facts[key].append(fact(value, source))
    elif key not in facts:
        facts[key] = fact(value, source)


def add_aliases(facts, names_to_target, src):
    """Command names that run the same file or function are one command: an alias group, with
    the shortest name, the one people type."""
    groups = {}
    for cmd, target in names_to_target.items():
        if isinstance(target, str):
            groups.setdefault(target, []).append(cmd)
    for names in groups.values():
        if len(names) > 1:
            add(facts, "aliases", {"names": names, "short": min(names, key=len)}, src)


def from_shows(repo, facts):
    """Folders and files that say the project runs on a phone, or has screens of its own."""
    for folder, what in (("ios", "an ios/ folder"), ("android", "an android/ folder")):
        if os.path.isdir(os.path.join(repo, folder)):
            add(facts, "mobile", what, folder + "/")
    if os.path.exists(os.path.join(repo, "pubspec.yaml")):
        add(facts, "mobile", "a Flutter app (pubspec.yaml)", "pubspec.yaml")
    if os.path.isdir(os.path.join(repo, "src-tauri")):
        add(facts, "ui", "a Tauri desktop app (src-tauri/)", "src-tauri/")


def from_package_json(repo, facts):
    text = read_text(os.path.join(repo, "package.json"))
    if text is None:
        return
    try:
        pkg = json.loads(text)
    except json.JSONDecodeError:
        return
    src = "package.json"
    name = pkg.get("name")
    add(facts, "name", name, src)
    add(facts, "description", pkg.get("description"), src)
    lic = pkg.get("license")
    add(facts, "license", lic if isinstance(lic, str) else None, src)
    repo_field = pkg.get("repository")
    add(facts, "repository", repo_field.get("url") if isinstance(repo_field, dict) else repo_field, src)
    add(facts, "homepage", pkg.get("homepage"), src)
    bins = pkg.get("bin")
    if isinstance(bins, dict):
        for cmd in bins:
            add(facts, "commands", cmd, src)
        add_aliases(facts, bins, src)
    elif isinstance(bins, str) and name:
        add(facts, "commands", name.split("/")[-1], src)
    deps = {**(pkg.get("dependencies") or {}), **(pkg.get("devDependencies") or {})}
    for dep in MOBILE_DEPS:
        if dep in deps:
            add(facts, "mobile", f"{dep} in its dependencies", src)
    for dep in UI_DEPS:
        if dep in deps:
            add(facts, "ui", f"{dep} in its dependencies", src)
    for f in pkg.get("files") or []:
        if isinstance(f, str) and f.lower().endswith((".html", ".htm")):
            add(facts, "ui", f"an HTML app in its package ({f})", src)
            break
    if name and not pkg.get("private"):
        add(facts, "install", f"npm install -g {name}" if bins else f"npm install {name}", src)


def from_pyproject(repo, facts):
    data = read_toml(os.path.join(repo, "pyproject.toml"))
    if not data:
        return
    src = "pyproject.toml"
    proj = data.get("project") or data.get("tool", {}).get("poetry") or {}
    name = proj.get("name")
    add(facts, "name", name, src)
    desc = proj.get("description")
    add(facts, "description", None if desc in PLACEHOLDERS else desc, src)
    lic = proj.get("license")
    if isinstance(lic, dict):
        lic = lic.get("text")
    add(facts, "license", lic if isinstance(lic, str) else None, src)
    urls = proj.get("urls") or {}
    add(facts, "homepage", urls.get("Homepage") or urls.get("homepage") or proj.get("homepage"), src)
    add(facts, "repository", urls.get("Repository") or urls.get("Source") or proj.get("repository"), src)
    for cmd in (proj.get("scripts") or {}):
        add(facts, "commands", cmd, src)
    add_aliases(facts, proj.get("scripts") or {}, src)
    # a pyproject alone doesn't mean it is on PyPI: only when it installs a command, or the
    # README itself says pip install
    readme = " ".join(read_text(os.path.join(repo, f)) or "" for f in ("README.md", "readme.md", "README"))
    if name and (proj.get("scripts") or re.search(rf"pip install\s+{re.escape(name)}\b", readme)):
        add(facts, "install", f"pip install {name}", src)


def from_cargo(repo, facts):
    data = read_toml(os.path.join(repo, "Cargo.toml"))
    if not data or "package" not in data:
        return
    src = "Cargo.toml"
    pkg = data["package"]
    name = pkg.get("name")
    add(facts, "name", name, src)
    add(facts, "description", pkg.get("description"), src)
    lic = pkg.get("license")
    add(facts, "license", lic if isinstance(lic, str) else None, src)
    add(facts, "repository", pkg.get("repository"), src)
    add(facts, "homepage", pkg.get("homepage"), src)
    bins = data.get("bin") or []
    for b in bins:
        add(facts, "commands", b.get("name"), src)
    if name:
        is_bin = bins or os.path.exists(os.path.join(repo, "src", "main.rs"))
        add(facts, "install", f"cargo install {name}" if is_bin else f"cargo add {name}", src)


def from_go_mod(repo, facts):
    text = read_text(os.path.join(repo, "go.mod"))
    if not text:
        return
    m = re.search(r"(?m)^module\s+(\S+)", text)
    if m:
        module = m.group(1)
        add(facts, "name", module.rstrip("/").split("/")[-1], "go.mod")
        add(facts, "install", f"go install {module}@latest", "go.mod")


def from_readme(repo, facts):
    for name in ("README.md", "readme.md", "Readme.md", "README.markdown", "README"):
        text = read_text(os.path.join(repo, name))
        if text is not None:
            break
    else:
        return
    lines = text.splitlines()
    title = None
    intro, in_fence, fence_lang, started, in_comment, in_alert = [], False, "", False, False, False
    for line in lines:
        stripped = line.strip()
        if in_comment or stripped.startswith("<!--"):
            in_comment = "-->" not in stripped
            continue
        if re.match(r"^\[[^\]]+\]:\s*\S", stripped):  # a link definition
            continue
        if stripped.startswith("> [!"):  # a GitHub alert box: its quoted lines are not the intro
            in_alert = True
            continue
        if in_alert and stripped.startswith(">"):
            continue
        in_alert = False
        if stripped.startswith("```") or stripped.startswith("~~~"):
            if in_fence:
                in_fence = False
            else:
                in_fence, fence_lang = True, stripped.strip("`~").strip().lower()
            if started:
                break
            continue
        if in_fence:
            continue
        if title is None:
            m = re.match(r"^#\s+(.+)$", stripped)
            if m:
                title = re.sub(r"[*_`]", "", m.group(1)).strip()
            continue
        if stripped.startswith("#"):
            if started:
                break
            continue
        if not stripped:
            if started:
                break
            continue
        if is_decoration(stripped):
            continue
        started = True
        intro.append(stripped)
    add(facts, "readme_title", title, name)
    add(facts, "readme_intro", " ".join(intro), name)
    for cmd in shell_lines(text):
        add(facts, "code_examples", cmd, name)


def is_decoration(line):
    """Badges, images, HTML wrappers and link-only lines are not prose."""
    if line.startswith(("<", "[![", "![", "|", "---", "> [!")):
        return True
    return bool(re.fullmatch(r"(\[[^\]]*\]\([^)]*\)\s*)+", line))


def shell_lines(text):
    """Commands from shell-like fenced blocks, without prompts or comments."""
    out, lang, in_fence = [], "", False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            if in_fence:
                in_fence = False
            else:
                in_fence, lang = True, stripped.strip("`~").strip().lower().split()[0] if stripped.strip("`~").strip() else ""
            continue
        if not in_fence or lang not in SHELL_FENCES or not stripped or stripped.startswith("#"):
            continue
        if lang in ("console", "terminal"):
            if not stripped.startswith("$ "):
                continue  # output lines
        cmd = stripped[2:] if stripped.startswith(("$ ", "> ")) else stripped
        out.append(cmd.strip())
    return out


def from_workflows(repo, facts):
    wf_dir = os.path.join(repo, ".github", "workflows")
    if not os.path.isdir(wf_dir):
        return
    found = []
    for name in sorted(os.listdir(wf_dir)):
        if not name.endswith((".yml", ".yaml")):
            continue
        text = read_text(os.path.join(wf_dir, name)) or ""
        rel = f".github/workflows/{name}"
        for line in text.splitlines():
            if not re.search(r"\b(os|runs-on|platform|target)\b\s*:", line):
                continue
            low = line.lower()
            for key, label in OS_NAMES:
                if key in low:
                    found.append((low.index(key), label, rel))
            for _, label, src in sorted(found):
                add(facts, "platforms", label, src)
            found = []


def from_languages(repo, facts):
    for fname, lang in LANGUAGE_FILES:
        if os.path.exists(os.path.join(repo, fname)):
            add(facts, "languages", lang, fname)


def from_images(repo, facts):
    for top in IMAGE_DIRS:
        base = os.path.join(repo, top)
        if not os.path.isdir(base):
            continue
        for root, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for f in sorted(files):
                if f.lower().endswith(IMAGE_EXT):
                    rel = os.path.relpath(os.path.join(root, f), repo).replace(os.sep, "/")
                    add(facts, "screenshots", rel, rel)
                    if SCREEN_SHOT.search(f.lower()):
                        add(facts, "ui", f"a picture of its screens ({rel})", rel)


def analyse(repo):
    repo = os.path.abspath(repo)
    facts = {key: [] for key in LIST_KEYS}
    for step in (from_package_json, from_pyproject, from_cargo, from_go_mod, from_readme,
                 from_workflows, from_languages, from_images, from_shows):
        step(repo, facts)
    if "name" not in facts:
        facts["name"] = fact(os.path.basename(repo.rstrip(os.sep)), ".")
    ordered = {k: facts[k] for k in SINGLE_KEYS if k in facts}
    ordered.update({k: facts[k] for k in LIST_KEYS})
    return ordered


def source_path(source):
    """`src/a.ts:12` or `src/a.ts#L12` -> `src/a.ts`."""
    return re.split(r"[:#]", source, maxsplit=1)[0] if source not in (".", "") else "."


def validate_facts(facts, repo):
    problems = []
    for key, entry in facts.items():
        entries = entry if isinstance(entry, list) else [entry]
        for i, e in enumerate(entries):
            where = f"{key}[{i}]" if isinstance(entry, list) else key
            if not isinstance(e, dict) or "value" not in e or "source" not in e:
                problems.append(f"{where}: needs value and source")
                continue
            if not os.path.exists(os.path.join(repo, source_path(e["source"]))):
                problems.append(f"{where}: source {e['source']} not found in the repo")
    return problems


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("repo", help="path to the repository")
    p.add_argument("--out", help="write the facts here instead of printing them")
    args = p.parse_args(argv)
    if not os.path.isdir(args.repo):
        print(f"not a directory: {args.repo}", file=sys.stderr)
        return 2
    facts = analyse(args.repo)
    text = json.dumps(facts, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    for problem in validate_facts(facts, args.repo):
        print(f"warning: {problem}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
