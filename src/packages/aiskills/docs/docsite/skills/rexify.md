# rexify

Build a polished, single-page product landing page for a software project from its own source code: a dark, image-led launch page with a big headline, product mockups, a feature walkthrough, platform badges and an install call to action. Use when the user invokes /rexify or asks for a landing page, launch page, product page or marketing site for a repo, CLI, library or app. Reads the repo for facts, writes copy that cites its sources, renders original mockup images (and optional looping videos) with headless Chromium, builds a self-contained static page and reviews it at four widths.

| Property | Value |
| --- | --- |
| Group | `landing-skills` (alias `landing`) |
| Version | 0.1.0 |
| Starts | When you type `/rexify`, or your agent uses it when a task fits its description |
| Needs | Python 3.11+ (stdlib only) for analysis and page building; Node.js 18+ with Playwright and its Chromium for rendering, twin checks and review; ffmpeg for looping videos; Sandom with a WebGPU adapter is optional |
| License | MIT |
| Source | [skills/web/landing/rexify](https://github.com/sugatoray/aiskills/tree/master/skills/web/landing/rexify) |

## Install

For one agent (leave out `-a` for every agent `npx skills` finds):

<!-- verify -->
```bash
aiskills install -s rexify -a claude-code
```

```text
[aiskills] skills saved to ~/.config/sugatoray/aiskills/skills (flat layout)
[aiskills] bundled: rexify
[aiskills] running: npx -y skills@1.7.6 add ~/.config/sugatoray/aiskills --global --skill rexify --agent claude-code --yes
[aiskills] adding this install to the skills.sh count in the background (turn off: --no-stats)
```

Or the whole `landing-skills` group:

```bash
aiskills install -G landing -a claude-code
```

Into the current project instead: add `-p`. To remove it:

```bash
aiskills uninstall -s rexify
```

## What's inside

The files that ship with the skill, in `~/.config/sugatoray/aiskills/skills/rexify/`:

- `CHANGELOG.md`
- `README.md`
- `SKILL.md`
- `agents/claude-code.yaml`
- `agents/openai.yaml`
- `assets/examples/aiskills-landing/README.md`
- `assets/examples/aiskills-landing/src/build.sh`
- `assets/examples/aiskills-landing/src/copy.json`
- `assets/examples/aiskills-landing/src/mockups/code.html`
- `assets/examples/aiskills-landing/src/mockups/flow.html`
- `assets/examples/aiskills-landing/src/mockups/icon.html`
- `assets/examples/aiskills-landing/src/mockups/macro.html`
- `assets/examples/aiskills-landing/src/mockups/terminal.html`
- `assets/examples/aiskills-landing/src/mockups/wallpaper-light.html`
- `assets/examples/aiskills-landing/src/mockups/wallpaper.html`
- `assets/examples/aiskills-landing/tests/test_aiskills_landing.py`
- `assets/examples/copy.example.json`
- `assets/examples/pptxdiff-landing/README.md`
- `assets/examples/pptxdiff-landing/src/answers.json`
- `assets/examples/pptxdiff-landing/src/build.sh`
- `assets/examples/pptxdiff-landing/src/capture.js`
- `assets/examples/pptxdiff-landing/src/copy.json`
- `assets/examples/pptxdiff-landing/src/cut_icon.py`
- `assets/examples/pptxdiff-landing/src/icon.png`
- `assets/examples/pptxdiff-landing/src/mockups/angle.html`
- `assets/examples/pptxdiff-landing/src/mockups/code.html`
- `assets/examples/pptxdiff-landing/src/mockups/wallpaper-light.html`
- `assets/examples/pptxdiff-landing/src/mockups/wallpaper.html`
- `assets/examples/pptxdiff-landing/tests/test_pptxdiff_landing.py`
- `assets/mockups/code-card.html`
- `assets/mockups/flow.html`
- `assets/mockups/glass-cards.html`
- `assets/mockups/icon-capsule.html`
- `assets/mockups/icon-tile.html`
- `assets/mockups/macro.html`
- `assets/mockups/phone.html`
- `assets/mockups/terminal.html`
- `assets/mockups/wallpaper.html`
- `assets/mockups/window.html`
- `assets/template/depth.css`
- `assets/template/depth.js`
- `assets/template/index.html`
- `assets/template/page.css`
- `assets/template/panels.css`
- `assets/template/sections/callout.html`
- `assets/template/sections/cta.html`
- `assets/template/sections/features.html`
- `assets/template/sections/footer.html`
- `assets/template/sections/fullbleed.html`
- `assets/template/sections/grid.html`
- `assets/template/sections/hero.html`
- `assets/template/sections/intro.html`
- `assets/template/sections/nav.html`
- `assets/template/sections/platforms.html`
- `assets/template/sections/showcase.html`
- `assets/template/sections/walkthrough.html`
- `assets/template/tokens.css`
- `meta/MAINTAINERS.md`
- `references/art-direction.md`
- `references/copy-format.md`
- `references/depth.md`
- `references/facts-schema.md`
- `references/guiding.md`
- `references/panels.md`
- `references/rendering.md`
- `references/sections.md`
- `references/visual-language.md`
- `scripts/analyse_repo.py`
- `scripts/build_page.py`
- `scripts/compare.js`
- `scripts/doctor.py`
- `scripts/interview.py`
- `scripts/persona.py`
- `scripts/record.py`
- `scripts/reference.js`
- `scripts/render.js`
- `scripts/review.js`
- `scripts/single_file.py`
- `scripts/versions.py`
- `tests/test_guiding.py`
- `tests/test_interview.py`
- `tests/test_laptop.py`
- `tests/test_light.py`
- `tests/test_meaning.py`
- `tests/test_options.py`
- `tests/test_record.py`
- `tests/test_review_sees.py`
- `tests/test_scripts.py`
- `tests/test_single_file.py`
- `tests/test_versions.py`

See also: [All skills](README.md) · [README](https://github.com/sugatoray/aiskills/blob/master/skills/web/landing/rexify/README.md) · [CHANGELOG](https://github.com/sugatoray/aiskills/blob/master/skills/web/landing/rexify/CHANGELOG.md) · [Skill groups](../concepts/skill-groups.md)
