# color-guru

Generate tonal color palettes from a reference hex color, or browse ten credited examples. Use when the user invokes /color-guru to get a standalone HTML palette gallery or versioned JSON with swatches and label contrast.

| Property | Value |
| --- | --- |
| Group | `colors-skills` (alias `colors`) |
| Version | 1.0.0 |
| Starts | When you ask for it: you type `/color-guru` (your agent doesn't start it on its own) |
| Needs | Python 3.9+ (standard library only). HTML tabs require a modern browser with JavaScript; the palette list works without JavaScript. |
| License | MIT |
| Source | [skills/colors/color-guru](https://github.com/sugatoray/aiskills/tree/master/skills/colors/color-guru) |

## Install

For one agent (leave out `-a` for every agent `npx skills` finds):

<!-- verify -->
```bash
aiskills install -s color-guru -a claude-code
```

```text
[aiskills] skills saved to ~/.config/sugatoray/aiskills/skills (flat layout)
[aiskills] bundled: color-guru
[aiskills] running: npx -y skills@1.7.6 add ~/.config/sugatoray/aiskills --global --skill color-guru --agent claude-code --yes
[aiskills] adding this install to the skills.sh count in the background (turn off: --no-stats)
```

Or the whole `colors-skills` group:

```bash
aiskills install -G colors -a claude-code
```

Into the current project instead: add `-p`. To remove it:

```bash
aiskills uninstall -s color-guru
```

## What's inside

The files that ship with the skill, in `~/.config/sugatoray/aiskills/skills/color-guru/`:

- `CHANGELOG.md`
- `README.md`
- `SKILL.md`
- `agents/openai.yaml`
- `assets/examples/color_guru_examples.html`
- `assets/examples/source-palettes.json`
- `assets/gallery.html`
- `meta/MAINTAINERS.md`
- `references/palette.schema.json`
- `scripts/color_guru.py`
- `tests/test_color_guru.py`

See also: [All skills](README.md) · [README](https://github.com/sugatoray/aiskills/blob/master/skills/colors/color-guru/README.md) · [CHANGELOG](https://github.com/sugatoray/aiskills/blob/master/skills/colors/color-guru/CHANGELOG.md) · [Skill groups](../concepts/skill-groups.md)
