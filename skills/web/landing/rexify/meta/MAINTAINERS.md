# Maintaining rexify

For people developing this skill, not read when answering a `/rexify` request (that's
`../SKILL.md`).

## Layout

- `../SKILL.md`: invocation entry point and workflow.
- `../README.md`: human-facing usage and installation.
- `../CHANGELOG.md`: version history; bump with `metadata.version` and the group's
  `../../.claude-plugin/plugin.json` in the same commit.
- `../agents/`: interface metadata for OpenAI and Claude Code agents.
- `../scripts/`: `analyse_repo.py` and `build_page.py` (stdlib Python); `render.js`,
  `compare.js`, `review.js` (Node, Playwright, loaded lazily).
- `../assets/template/`: `index.html` shell, `sections/*.html` partials (a small Mustache
  subset: `{{x}}`, `{{{x}}}`, `{{#x}}`, `{{^x}}`, dotted keys), `tokens.css`, `page.css`.
- `../assets/mockups/`: generic mockups; every one declares `rexify:size` and marks its
  replaceable parts with `data-fill`. Never put a real product's name, logo or text here.
- `../assets/examples/copy.example.json`: fictional, uses example.com.
- `../references/`: loaded on demand by the agent.
- `../tests/test_scripts.py`: scripts, template, mockups and layout.
- `../tests/test_laptop.py`: the panels page at laptop widths (wide hero, split sections,
  walkthrough shot, legibility review, shown twice); imports its helpers from `test_scripts.py`.
- `../tests/test_options.py`: page options (`--mobile`, the dark/light switch, `--persona`); imports its helpers from `test_scripts.py`.

## Template engine trap

The renderer does not support a section nested inside a section of the same name (for
example a `{{#list}}` wrapper around a `{{#list}}` loop): the inner one runs once per item
of the outer. Emit the wrapper unconditionally and hide it with `:empty` in CSS.

## Tests

From the repo root:

```bash
python3 -m unittest discover -s skills/web/landing/rexify/tests -p 'test_*.py'
```

Tests that render, compare, loop or review start Chromium through Playwright. They skip
when Chromium can't launch (the check really launches it), and the loop test also needs
ffmpeg. No test needs a GPU; the Sandom path is checked only for its fallback.
