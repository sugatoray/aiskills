---
name: style-platos-key
description: "Create a self-contained single-page HTML research article or explainer inspired by the editorial design and interactive scientific figures of Hazy Research's Plato's Key. Use when asked for /style-platos-key or a web page in that visual style."
license: MIT
compatibility: "Creates standalone HTML; a browser is useful for verification."
metadata:
  name: style-platos-key
  type: skill
  author: sugatoray
  version: "1.1.0"
  source_url: "https://github.com/sugatoray/aiskills/tree/master/skills/web/design/style-platos-key"
---

# Plato's Key editorial style

Create a finished, self-contained single-page HTML article in the visual spirit of [Plato's Key](https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key). Read [references/STYLE.md](references/STYLE.md) for the design recipe, [references/ANIMATION.md](references/ANIMATION.md) for staged animation, and [assets/example.html](assets/example.html) for a working original example. Paths are relative to this skill.

## Usage

`/style-platos-key [[ topic, content, audience, and optional assets ]] [-o output.html]`

Use the requested output path when supplied; otherwise choose a descriptive `.html` filename. Preserve the user's facts and citations. When a fact or image is missing, avoid inventing evidence or attributing it to the reference site. Ask only when essential to proceed.

## Workflow

1. Shape the user's material into a concise article: title, metadata and byline when provided, optional wide hero, introductory thesis, a small set of findings, numbered sections, figures with informative captions, and a closing section. Adapt the structure to the content; do not fabricate authors, dates, results, or citations.
2. Apply the design recipe. Use original, topic-specific text and visuals; do not copy the article's illustration, logos, authors, text, or institutional branding. A self-contained inline SVG is a useful alternative to a hero image. For a supplied image, embed it only if permitted; include descriptive alt text.
3. Write complete standalone HTML with CSS and any JavaScript inline. Use system font fallbacks; do not depend on network fonts, libraries, images, or a build step. Use semantic landmarks, a single h1, real headings and lists, working links, visible keyboard focus and sufficient color contrast. Add a viewport meta tag and fluid narrow-screen layout.
4. Where an animation clarifies the story, implement the staged SVG pattern in [references/ANIMATION.md](references/ANIMATION.md): animated position, rotation or scale, selectable stages, synchronized caption and visual state, and user-controlled play/pause. Show a meaningful static default and preserve the explanation without JavaScript. Do not autoplay by default; respect `prefers-reduced-motion`.
5. Open and inspect the output at mobile and desktop widths when a browser is available. Exercise every control by mouse and keyboard, check for overflow, console errors and missing assets, and confirm it works offline. If browser testing is unavailable, run available structural checks and report the limitation. Deliver the actual HTML file and its path or link, not just code or a description.
