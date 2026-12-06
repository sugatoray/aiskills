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
| `install` | list | manifests: `npm install -g` (or `npm install`), `pip install`, `cargo install` (or `cargo add`), `go install` |
| `commands` | list | package.json `bin`, pyproject `[project.scripts]`, Cargo `[[bin]]` |
| `code_examples` | list | README shell blocks (`sh`, `bash`, `console` and the like), with `$ ` prompts and output lines removed |
| `platforms` | list | CI workflow `os`/`runs-on` values mapped to Linux, macOS, Windows, FreeBSD |
| `languages` | list | which manifests exist (package.json, pyproject.toml, Cargo.toml, go.mod and others) |
| `screenshots` | list | images under docs/, doc/, assets/, images/, img/, screenshots/, media/ and .github/ (never node_modules or vendor) |

Missing facts are simply absent. The script prints a warning for a fact whose source file
doesn't exist. Treat facts as a starting point: read the README and the code yourself
before writing claims, and cite the file that actually says each one.
