#!/usr/bin/env python3
"""The recorded process: every step that made a page, written as one line of landing/build.sh,
so the page can be made again exactly, from anywhere.

render.js, build_page.py and single_file.py call record() when given --record FILE or when
REXIFY_RECORD names the file. Each line is the command with the page's own files relative to
the record's folder (other paths stay absolute) and the skill's scripts as $REXIFY, so the
folder can move and the skill can live elsewhere (REXIFY=/path/to/rexify bash build.sh).
A step run again (the same outputs) replaces its line where it stood; renders stay before
the build, and the build before the single file. render.js writes the same format.
"""
import os
import re
import shlex

HEADER = """#!/usr/bin/env bash
# Made by rexify: every step that made this page, in order. Run it to make the page again;
# set REXIFY to the rexify skill folder if it has moved.
set -euo pipefail
cd "$(dirname "$0")"
REXIFY="${{REXIFY:-{skill}}}"
"""
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGES = {"render.js": 1, "build_page.py": 2, "single_file.py": 3}
PATHLIKE = re.compile(r"\.(html?|json|png|webp|jpe?g|gif|svg|mp4|webm|css|js|md|sh|txt)$", re.I)
STEP = re.compile(r'^\S+ "\$REXIFY/scripts/([\w.]+)" .*  # out: (.+)$')


def target(record_file):
    """The record file asked for: a --record value, else REXIFY_RECORD, else None."""
    return record_file or os.environ.get("REXIFY_RECORD") or None


def word(arg, root):
    if arg.startswith("-") or not (arg in (".", "..") or "/" in arg or PATHLIKE.search(arg)):
        return shlex.quote(arg)
    full = os.path.abspath(arg)
    if full == root or full.startswith(root + os.sep):
        return shlex.quote(os.path.relpath(full, root))
    return shlex.quote(full)


def record(record_file, interpreter, script, args, outputs):
    """Add (or replace) the step `interpreter $REXIFY/scripts/script args` that wrote outputs."""
    record_file = os.path.abspath(record_file)
    root = os.path.dirname(record_file)
    os.makedirs(root, exist_ok=True)
    key = " ".join(word(o, root) for o in outputs)
    line = f'{interpreter} "$REXIFY/scripts/{script}" {" ".join(word(a, root) for a in args)}  # out: {key}'
    lines = []
    if os.path.exists(record_file):
        with open(record_file, encoding="utf-8") as f:
            lines = [l for l in f.read().splitlines() if STEP.match(l)]
    for i, old in enumerate(lines):
        if STEP.match(old).group(2) == key:
            lines[i] = line
            break
    else:
        stage = STAGES.get(script, 2)
        at = len(lines)
        for i, old in enumerate(lines):
            if STAGES.get(STEP.match(old).group(1), 2) > stage:
                at = i
                break
        lines.insert(at, line)
    with open(record_file, "w", encoding="utf-8") as f:
        f.write(HEADER.format(skill=SKILL) + "\n".join(lines) + "\n")
    os.chmod(record_file, 0o755)
    return line


def strip(argv):
    """argv without --record FILE (or --record=FILE), and the file given, if any."""
    out, given, i = [], None, 0
    while i < len(argv):
        a = argv[i]
        if a == "--record" and i + 1 < len(argv):
            given = argv[i + 1]
            i += 2
            continue
        if a.startswith("--record="):
            given = a.split("=", 1)[1]
        else:
            out.append(a)
        i += 1
    return out, given


def main(argv=None):
    """record.py FILE INTERPRETER SCRIPT OUTPUT... -- ARG...: how render.js records itself."""
    import sys
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv or len(argv[:argv.index("--")]) < 4:
        raise SystemExit("usage: record.py FILE INTERPRETER SCRIPT OUTPUT... -- ARG...")
    head, args = argv[:argv.index("--")], argv[argv.index("--") + 1:]
    record(head[0], head[1], head[2], args, head[3:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
