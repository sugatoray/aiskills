#!/usr/bin/env python3
"""Write the persona brief that the page is designed by.

    python3 scripts/persona.py --out landing/persona.md [--persona NAME|FILE|ROLE]

With no --persona (or `default`, `art-direction`), the brief is references/art-direction.md:
the design lead this skill designs as by default. A Markdown file replaces it; anything
else is read as a role ("editorial magazine art director") and becomes a short brief for
that role, whose review checklist is written before designing. Whoever the persona is, the
house checks from art-direction.md are kept.
"""

import argparse
import os
import re
import sys
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
ART_DIRECTION = os.path.join(os.path.dirname(HERE), "references", "art-direction.md")
DEFAULT_NAMES = ("default", "art-direction", "art-direction.md")
HOUSE = "House checks"
CHECKLIST = "Review checklist"


@dataclass
class Brief:
    kind: str          # "default", "file" or "role"
    source: str        # the file it came from, or the role
    text: str
    warnings: list = field(default_factory=list)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def section(text, heading):
    """The body of the `## heading` section, up to the next `## `; "" if there is none."""
    m = re.search(rf"(?m)^## {re.escape(heading)}[^\n]*\n(.*?)(?=^## |\Z)", text, re.S)
    return m.group(1).strip() if m else ""


def house_checks():
    return f"## {HOUSE}\n\n{section(read(ART_DIRECTION), HOUSE)}\n"


def with_house_checks(text):
    if re.search(rf"(?m)^## {HOUSE}", text):
        return text
    return text.rstrip() + "\n\n" + house_checks()


def role_brief(role):
    return f"""# Persona: {role}

Design this page as the top performer in **{role}** would: their eye, their references,
their habits, their quality bar. This replaces the default art direction; the facts, the
copy rules and the house checks stay.

If the `/prodigy` skill is available, run `/prodigy {role}` first and take the persona's
principles, decision rules and pitfalls from its playbook.

## How you work

Before designing, decide as this persona and write down here, in a few lines each:

- the story: what a visitor must see in the first five seconds;
- the look: layout, type, colour and motion, and what this persona would never do;
- which `--layout` and `--mode` suit it, and which mockups to make.

## {CHECKLIST}

Replace this paragraph with five to eight checks this persona would hold the page to,
each one answerable from the screenshots. Review the page against them before handing it
over.

{house_checks()}"""


def resolve(persona):
    """Turn a --persona value into a Brief."""
    if persona is None or persona.strip().lower() in DEFAULT_NAMES:
        return Brief("default", ART_DIRECTION, read(ART_DIRECTION))
    value = persona.strip()
    path = os.path.expanduser(value)
    if os.path.isfile(path):
        text = read(path)
        warnings = []
        if not section(text, CHECKLIST):
            warnings.append(f"{path} has no '## {CHECKLIST}'; only the house checks will be reviewed")
        return Brief("file", path, with_house_checks(text), warnings)
    if path.endswith(".md") or os.sep in path:
        raise ValueError(f"persona file {value} not found")
    return Brief("role", value, role_brief(value))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--persona", help="a persona file (.md) or a role; default: references/art-direction.md")
    p.add_argument("--out", required=True, help="where to write the brief, e.g. landing/persona.md")
    args = p.parse_args(argv)
    try:
        brief = resolve(args.persona)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(brief.text)
    where = {"default": f"the default persona ({brief.source})",
             "file": f"the persona in {brief.source}",
             "role": f"a brief for the role '{brief.source}'; write its review checklist before designing"}
    print(f"wrote {args.out}: {where[brief.kind]}")
    for w in brief.warnings:
        print(f"warning: {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
