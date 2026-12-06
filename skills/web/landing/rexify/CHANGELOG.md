# Changelog

All notable changes to this skill are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] - 2026-12-06

### Added

- `/rexify` instructions: read the repo, pitch, write cited copy, render mockups, build,
  lint and review a landing page.
- `scripts/analyse_repo.py`: facts with sources from manifests, README, CI workflows and
  image folders.
- `scripts/build_page.py`: a twelve-section template renderer with copy lint (headline
  length, wordy blocks, filler words, missing or unknown sources, missing images or alt).
- `scripts/render.js`: HTML mockups to PNG with Playwright by default, an opt-in Sandom
  path used only with a WebGPU adapter, and looping MP4s from a virtual clock (`setT(t)`).
- `scripts/compare.js`: pixel-diff check of an HTML twin against a real screenshot.
- `scripts/review.js`: screenshots and checks at three widths.
- Seven original mockups, CSS tokens, a fictional example, and references.
