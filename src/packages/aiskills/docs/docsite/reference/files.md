# Files and schemas reference

What `aiskills` writes and where, and the exact fields of every file and JSON output it produces or reads; this page is exhaustive.

## The install folder

`~/.config/sugatoray/aiskills/` (or [`AISKILLS_HOME`](environment.md#aiskills_home)), written by every sync (`install`, `sync`, `list` and `groups`; never by `npm install`):

```text
~/.config/sugatoray/aiskills/
├── aiskills.json                     marks the folder as an aiskills folder; last sync
├── sample_aiskillsconfig.json        an example config file (every key, each kind of alias); never read
├── skills/                           the skills, flat or nested; replaced on every sync
├── .aiskills/layout.json             each skill's original folder
└── .claude-plugin/marketplace.json   the repo's marketplace file, used for groups
```

`skills/` is built in a temporary `.skills.tmp-<pid>` folder next to it, then swapped in.

## `aiskills.json`

```json
{
  "package": "@sugatoray-ai/aiskills",
  "version": "1.0.0",
  "layout": "flat",
  "installedAt": "2026-11-06T10:26:01.152Z",
  "skills": "/home/me/.config/sugatoray/aiskills/skills"
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `package` | string | Always `@sugatoray-ai/aiskills`. Its presence is what makes a folder safe for `aiskills` to replace or delete. |
| `version` | string | The package version that wrote the folder. |
| `layout` | `"flat"` \| `"nested"` | The layout of `skills/`, reused by the next sync unless overridden. |
| `stats` | boolean, optional | Written by `--stats` / `--no-stats`: whether `aiskills install` adds installs to the [skills.sh count](../concepts/install-count.md). Kept by later syncs; absent means on. |
| `installedAt` | string (ISO 8601) | When the folder was last synced. |
| `skills` | string (absolute path) | The `skills/` folder. |

## Config files

Written by [`aiskills config`](cli.md#config). Each is a JSON object of key → value, for example `{"agents": "claude-code,codex", "layout": "nested"}`; the keys and values are listed under [`config`](cli.md#config).

| File | Written by | Notes |
| --- | --- | --- |
| `~/.config/sugatoray/aiskillsconfig.json` | `aiskills config <key> <value>` (`--global`) | Your defaults and aliases. Outside the install folder, so `uninstall --purge` keeps it, and `AISKILLS_HOME` doesn't move it; [`AISKILLS_USER_CONFIG`](environment.md#aiskills_user_config) names a different file. |
| `./.aiskills.json` | `aiskills config --project <key> <value>` | Defaults for the current folder; win over the user file. Commit it to share them with a project. |

The user file is named `aiskillsconfig.json` so it isn't mistaken for the install folder's own [`aiskills.json`](#aiskillsjson): that one is written by aiskills on every sync and records the folder; the config file holds only what you set.

**An example:** every sync copies `sample_aiskillsconfig.json` (from the package's `examples/` folder) into the install folder. It sets every key and has each kind of alias, laid out as `aiskills config` writes a file. It is only an example: its name isn't a config file's, so nothing reads it. To use parts of it, set them with `aiskills config`, or copy it to `~/.config/sugatoray/aiskillsconfig.json` and remove what you don't want.

Keys `aiskills` doesn't know (from a newer version) are ignored. A file that isn't valid JSON stops every command that reads settings, with [`is not valid JSON`](errors.md#config-file-not-valid-json).

## `.aiskills/layout.json`

Written when the package is built, and copied to the install folder.

```json
{
  "format": 1,
  "description": "skills/ is flat (skills/<name>/). …",
  "skills": {
    "create-lib-docs": "docs/create-lib-docs",
    "scrolls-setup": "scrolls/scrolls-setup"
  },
  "extras": ["scrolls/README.md", "scrolls/.claude-plugin/plugin.json"],
  "ignored": ["development/meta/", "development/repo-related/meta/", "development/review/meta/", "diagrams/meta/", "docs/meta/", "image-styles/meta/", "newsletters/meta/", "newsletters/newsletter-ai/", "personas/meta/", "productivity/meeting-agenda/meta/screenshots/", "productivity/meta/", "scrolls/meta/", "stata/meta/", "video-related/meta/", "web/landing/meta/", "web/landing/rexify/assets/examples/aiskills-landing/aiskills-landing.html", "web/landing/rexify/assets/examples/pptxdiff-landing/pptxdiff-landing.html", "web/meta/"]
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `format` | number | Version of this file's shape; currently `1`. |
| `description` | string | A note for people reading the file. |
| `skills` | object: skill name → string | Each skill's original folder, relative to the repo's `skills/`. Used for `--nested` and for groups. |
| `extras` | string[] | Files outside any skill folder (READMEs and `plugin.json`), stored in the package under `.aiskills/nested/` at these paths. |
| `ignored` | string[] | Paths a `.skillsignore` left out of the package. Folders end with `/`. In this version: every group's and subgroup's `meta/` folder, from `skills/.skillsignore`; `newsletters/newsletter-ai/`, from `skills/newsletters/.skillsignore`; `productivity/meeting-agenda/meta/screenshots/`, from `skills/productivity/meeting-agenda/.skillsignore`; and rexify's example pages, `web/landing/rexify/assets/examples/aiskills-landing/aiskills-landing.html` and `web/landing/rexify/assets/examples/pptxdiff-landing/pptxdiff-landing.html`, from `skills/web/landing/rexify/.skillsignore`. A `meta/` inside a skill folder ships. |

## The package

```text
@sugatoray-ai/aiskills/
├── bin/aiskills.mjs, bin/aix.mjs     the commands (aiskills and ais share one file)
├── src/scripts/core/                 cli.mjs, installer.mjs
├── skills/<skill>/                   the skills, flat
├── .aiskills/layout.json, .aiskills/nested/
├── .claude-plugin/marketplace.json
└── README.md, CHANGELOG.md, SECURITY.md, LICENSE, package.json
```

That is everything the package contains. What builds it stays in the repo: `src/scripts/pack/` (copies the skills in at `npm pack`), `src/scripts/docs/` (builds these docs and the banner), `src/test/` and `docs/`.

Files named `.gitignore` and `.npmignore` inside the skills are stored as `_gitignore` and `_npmignore`, because npm drops the real names; every sync renames them back. The package has no JavaScript API: only the commands are public.

## `aiskills groups --json`

```json
{
  "groups": [
    {
      "name": "scrolls-skills",
      "alias": "scrolls",
      "description": "Scrolls: a git-native markdown system …",
      "skills": ["scrolls-help", "scrolls-hide", "…"]
    }
  ],
  "ungrouped": []
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `groups[].name` | string | The group name from `marketplace.json`. |
| `groups[].alias` | string | The name without a trailing `-skills`. |
| `groups[].description` | string | From `marketplace.json`; may be empty. |
| `groups[].skills` | string[] | Skill names, sorted. |
| `ungrouped` | string[] | Bundled skills in no group, sorted. |

## `npx skills list --json` rows

`aiskills` reads these (from `npx skills list --json [--global]`) to know what is installed. It never writes them. Fields as reported by `skills@1.7.6`:

| Field | Type | Used for |
| --- | --- | --- |
| `name` | string | The skill name. |
| `source` | string | Where it was installed from: a folder path, or `owner/repo`. |
| `sourceType` | string | `local` for a folder, `github` for GitHub. |
| `scope` | string | `global` or `project`. |
| `agents` | string[] | Agents it's installed for, as display names such as `Claude Code` (shown by `installed`). |
| `path`, `sourceUrl`, `status` | string | Also present in `skills@1.7.6`; not used by `aiskills`. |

A row is **from this package** when `sourceType` is `local` and `source` is the install folder.

## Written by `npx skills`

The agents' skill folders (`~/.claude/skills/`, `~/.agents/skills/`, …, or the project's with `-p`) and `npx skills`' own records, such as a project's `skills-lock.json`. `aiskills` doesn't touch them directly.

See also: [How aiskills works](../concepts/how-it-works.md) · [Layouts](../concepts/layouts.md)
