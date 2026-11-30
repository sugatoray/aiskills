# Design recipe

Reference observed: [Hazy Research, Plato's Key](https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key), accessed 2026-11-29. The aim is a transferable visual language, not a replica.

- **Composition:** white canvas; full-width deep cardinal-red header, with a centered inner row matching the article width. Use a restrained identity at left and one or two simple links at right. Keep the masthead in normal flow.
- **Measure and rhythm:** centered reading column approximately 670–700px wide, with comfortable side padding and generous space above the article. A wide landscape hero spans the column. Paragraphs have a relaxed ~1.6–1.7 line height, ~18px desktop body size and clear spacing. Avoid cards, shadows, excessive decoration, and oversized dashboard UI.
- **Type hierarchy:** expressive dark serif title and section headings; neutral sans-serif body, navigation, and captions. Source uses the DM Serif and DM Sans families; use local/system fallbacks to keep the file standalone. Metadata is small muted gray; byline is understated and may be linked.
- **Color:** deep red masthead close to `#8c1515`, warm red links near `#b63629`, white background, charcoal text near `#212121`, muted gray captions and rules. Confirm text contrast for the chosen shades.
- **Narrative:** short opening paragraphs establish question and answer; numbered findings and sections carry the argument. Use inline links and sparing bold or italic emphasis. Provide precise figure numbers, descriptive captions and text explanations.
- **Figures:** quiet inline SVG, charts or diagrams integrated with the prose. The reference uses step-selectable explanations with a play/pause control; reproduce the idea with meaningful controls only if relevant. State changes must update the explanation and visual together. Provide a readable static state without JS and avoid autoplay; support reduced motion.
- **Hero:** the source uses a panoramic, warmly lit, whimsical 3D illustration with a gold glow. Use an original, content-appropriate illustration or self-contained SVG, not the source's image or branding. It is optional when the topic does not need one.
- **Responsive:** preserve a single reading column, scale the figure within the viewport, allow masthead links and controls to wrap, and avoid horizontal scrolling at 320px. Keep text selectable and maintain visible focus.
