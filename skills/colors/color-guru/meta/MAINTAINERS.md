# Maintaining Color Guru

The source palette data is in `assets/examples/source-palettes.json`. Keep
the example gallery reproducible from those data and `assets/gallery.html`.
Update the skill metadata version and changelog for user-visible changes.

From the skill directory, with `jsonschema` and optionally Playwright installed:

```sh
python3 -m unittest discover -s tests
COLOR_GURU_BROWSER=1 python3 -m unittest discover -s tests
python3 scripts/color_guru.py --examples > assets/examples/color_guru_examples.html
```

For browser tests, install Playwright Chromium or set `CHROMIUM` to a system
Chromium executable. Run tests from a full checkout to verify the root
marketplace registration.
