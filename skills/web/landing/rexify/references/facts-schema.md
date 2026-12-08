# facts.json

`analyse_repo.py REPO --out facts.json` writes the facts it can find, each with the file it
came from. It reads files only; it runs nothing in the repo and fetches nothing.

```json
{
  "name": {"value": "tidewatch", "source": "package.json"},
  "commands": [{"value": "tidewatch", "source": "package.json"}]
}
```

Every fact is `{"value", "source"}`. `source` is a repo-relative path (`.` when the value
was guessed from the folder name).

| Key | Kind | Where it looks |
| --- | --- | --- |
| `name` | one | package.json, pyproject.toml, Cargo.toml, go.mod, README title, folder name |
| `description` | one | the same manifests |
| `license` | one | manifests |
| `repository`, `homepage` | one | manifests |
| `readme_title`, `readme_intro` | one | README: first heading, first paragraph after badges |
| `install` | list | manifests: `npm install -g` (or `npm install`), `pip install` (only when the pyproject installs a command or the README says `pip install`; a `pyproject.toml` alone doesn't mean it is on PyPI), `cargo install` (or `cargo add`), `go install` |
| `commands` | list | package.json `bin`, pyproject `[project.scripts]`, Cargo `[[bin]]` |
| `aliases` | list | names in package.json `bin` or pyproject `[project.scripts]` that run the same file or function: `{"names": [...], "short": "..."}`. The interview asks which name the page shows (suggesting the shortest, the one people type) and the lint keeps the copy to it |
| `code_examples` | list | README shell blocks (`sh`, `bash`, `console` and the like), with `$ ` prompts and output lines removed |
| `platforms` | list | CI workflow `os`/`runs-on` values mapped to Linux, macOS, Windows, FreeBSD |
| `languages` | list | which manifests exist (package.json, pyproject.toml, Cargo.toml, go.mod and others) |
| `screenshots` | list | images under docs/, doc/, assets/, images/, img/, screenshots/, media/ and .github/ (never node_modules or vendor) |
| `mobile` | list | evidence the project runs on a phone: an `ios/` or `android/` folder, `pubspec.yaml` (Flutter), React Native, Expo, Capacitor, Ionic or NativeScript in package.json. None means the page should not show a phone |
| `ui` | list | evidence of screens of its own: React, Vue, Svelte, Angular, Solid, Preact, Next, Electron or Tauri in package.json, or a `src-tauri/` folder, an HTML file in package.json's `files` (an HTML app), or a picture whose name says it shows a screen (`screenshot`, `demo`, `preview`, `-view`). None means a command-line or library project: show its terminal and code |

Missing facts are simply absent. The script prints a warning for a fact whose source file
doesn't exist. Treat facts as a starting point: read the README and the code yourself
before writing claims, and cite the file that actually says each one.
