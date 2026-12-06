# Maintaining the web/landing subgroup

Family-wide maintainer notes for the skills under `skills/web/landing/`. Not read when answering any
request; each skill's own `SKILL.md` is what's read at invocation time. For a skill's own
layout and versioning, see its `meta/MAINTAINERS.md`:

- [`rexify/meta/MAINTAINERS.md`](../rexify/meta/MAINTAINERS.md)

This `meta/` folder is for maintainers of this repo: `skills/.skillsignore` keeps every
group- and subgroup-level `meta/` out of the npm package (`/web/*/meta/`).

## Claude Code plugin manifest (`.claude-plugin/plugin.json`)

The root `.claude-plugin/marketplace.json` lists it as `"source": "./web/landing"` (resolved
against `metadata.pluginRoot: "./skills"`). The npm package derives the group alias `landing`.

**Keep it in sync, every time:**

- **Version:** `plugin.json`'s `"version"` must equal `rexify/SKILL.md`'s
  `metadata.version` (both `0.1.0` today), bumped in the same commit.
- **New skill:** add its `./<skill-name>` path to `"skills"` and a row to `../README.md`.

**Validate before pushing** (from the repo root): `claude plugin validate skills/web/landing --strict`
and `claude plugin validate .claude-plugin/marketplace.json --strict`.
