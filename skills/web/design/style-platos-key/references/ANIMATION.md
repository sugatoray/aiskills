# Staged animated figures

Use the original, standalone [example](../assets/example.html) as a concrete implementation. Adapt the shapes and metaphors to the new topic; do not copy the reference article's figures, data, or branding.

## Design and motion

- Break an explanation into two to five named stages. Draw one stable responsive SVG scene with a `viewBox`, concise title and description, quiet lines, restrained accent colors, and labels legible on a narrow screen. Show movement or transformation that actually conveys each stage: translate, rotate, scale, reveal a path, or highlight a relevant object. Avoid decorative motion disconnected from the explanation.
- Model the current stage as a single source of truth. Every stage transition updates the SVG state, selected button (`aria-pressed`), and the corresponding plain-language caption together. Use CSS transitions for visual interpolation; set target state explicitly so direct jumps and interrupted transitions resolve correctly.
- Offer native buttons for each stage and an explicit Play/Pause control. Default to paused: start playback only on user action, advance at a readable pace, and ensure Pause stops it. Selecting a stage pauses playback. Clearly label the currently available action. Specify whether the sequence loops; the supplied example loops.
- Render a meaningful first state and a readable static explanation in the initial HTML. Hide controls until initialization succeeds and provide a no-JavaScript explanation. Keep content usable offline with inline CSS, script and SVG. Use meaningful figure and caption text, keyboard-accessible buttons, visible focus, and a polite status update without narrating every animation frame.
- Honor `prefers-reduced-motion`: remove transitions, do not autoplay, and disable automatic playback while leaving manual stage selection available. Respond if the preference changes during playback.

## Verification

Run the included behavior tests and verify in a browser at desktop and narrow mobile widths: each button updates the drawing and description, Play advances and Pause stops, selecting a stage interrupts playback, reduced motion remains static, controls are keyboard-operable, the page works with JavaScript disabled and offline, and there is no clipping or horizontal overflow. Test motion preference changes and check the console. If a browser is unavailable, report that limitation rather than claiming visual verification.
