# style-platos-key

Create a self-contained single-page HTML research article or explainer inspired by the editorial design and interactive scientific figures of Hazy Research's Plato's Key. Use when asked for /style-platos-key or a web page in that visual style.

| Property | Value |
| --- | --- |
| Group | `design-skills` (alias `design`) |
| Version | 1.1.0 |
| Starts | When you type `/style-platos-key`, or your agent uses it when a task fits its description |
| Needs | Creates standalone HTML; a browser is useful for verification. |
| License | MIT |
| Source | [skills/web/design/style-platos-key](https://github.com/sugatoray/aiskills/tree/master/skills/web/design/style-platos-key) |

## Install

For one agent (leave out `-a` for every agent `npx skills` finds):

<!-- verify -->
```bash
aiskills install -s style-platos-key -a claude-code
```

```text
[aiskills] skills saved to ~/.config/sugatoray/aiskills/skills (flat layout)
[aiskills] bundled: style-platos-key
[aiskills] running: npx -y skills@1.7.6 add ~/.config/sugatoray/aiskills --global --skill style-platos-key --agent claude-code --yes
[aiskills] adding this install to the skills.sh count in the background (turn off: --no-stats)
```

Or the whole `design-skills` group:

```bash
aiskills install -G design -a claude-code
```

Into the current project instead: add `-p`. To remove it:

```bash
aiskills uninstall -s style-platos-key
```

## What's inside

The files that ship with the skill, in `~/.config/sugatoray/aiskills/skills/style-platos-key/`:

- `CHANGELOG.md`
- `README.md`
- `SKILL.md`
- `agents/claude-code.yaml`
- `agents/openai.yaml`
- `assets/example.html`
- `meta/MAINTAINERS.md`
- `references/ANIMATION.md`
- `references/STYLE.md`
- `tests/test_animation.cjs`
- `tests/test_style.py`

See also: [All skills](README.md) · [README](https://github.com/sugatoray/aiskills/blob/master/skills/web/design/style-platos-key/README.md) · [CHANGELOG](https://github.com/sugatoray/aiskills/blob/master/skills/web/design/style-platos-key/CHANGELOG.md) · [Skill groups](../concepts/skill-groups.md)
