# Before showing a prototype

Each item below was a defect the user caught on a shown mockup. Checking them first saves a review round.

## Readability and look

- Body text at least 17px, contrast AA in both themes, code names legible in the display font.
- Lighthouse accessibility at 95 or more in both themes: it catches what a screenshot hides (an icon or logo link without an accessible name, skipped heading levels, unlabelled inputs).
- Not AI-looking, elements: no generic three-card grids, glassmorphism, gradient text, purple-blue washes, emoji icons, marquees, empty voids in cards, a pulsing status dot, bounce easing on everything.
- Not AI-looking, tics: a small tracked label above every heading (one per page at most, never two stacked), section numbers 01 / 02 / 03 where the order carries no information, the hero-metric grid (big number, small label, decorative mini-chart), monospace used to look technical instead of for code or data, a coloured bar down one side of a rounded box.
- Not AI-looking, whole looks: when the brief left the look free and the result is one of these, it came from habit and not from the Round 2 hooks, so rework it: cream ground with a contrasty serif and a terracotta accent; near-black with one neon accent and glows; editorial hairlines with an italic display serif and small tracked mono labels; flat saturated colour with black boxes and hard offset shadows. A look the brief asked for stays.
- Fonts: Space Grotesk, Inter as a display face, Playfair Display, Fraunces, DM Sans, IBM Plex and Instrument Serif are the faces everyone reaches for. Pick one only for a reason the brief gives.
- Grid and flex children get `min-width: 0`: a nowrap chip row or badge otherwise widens its column past 375px.
- First screen, by surface mode. Experience and Persuade: the hero may fill it (`min-height: 100svh`, content centred), and the next section never peeks in at load, where its scroll-triggered reveal has not fired yet and it shows as a half-hidden fragment. Read (blog, docs, wiki): the first article titles or the content are visible without scrolling at 375 and 1440px, so the hero stays under about 60% of the screen. Operate (service site, app): the quick actions are above the fold.
- Body measure 65 to 75 characters on wide screens; headings balanced (`text-wrap: balance`).
- The real copy is read at each of the four widths: no orphan punctuation at a line start (French ` :`, ` ;`, ` !`, ` ?` take a non-breaking space), no command or flag split across lines (`--flag` in `<code>` with `white-space: nowrap`), no truncated placeholder.
- Navigation at 375px: every destination of the desktop menu is reachable without scrolling the page (a disclosure menu, a drawer or a bottom bar). Hiding the links with `display: none` and nothing in their place is the defect.
- States, not only the resting page: hover, keyboard focus, disabled, loading, empty, error, overlong content.
- Browser surfaces take the palette: text selection, caret, focus ring, scrollbar, underline offset.

## Screenshots

Run `${CLAUDE_SKILL_DIR}/scripts/screenshot.sh <url> <out-dir>`: it captures 375, 768, 1440 and 2560px in both themes and names each file after its width and theme. Name the theme of each capture when showing it.

Open every capture before showing or judging it: a blank, unstyled or error page is a failed capture, not a finding about the site.

- **Theme.** The script emulates `prefers-color-scheme` and seeds the `theme` key in `localStorage` with `light` or `dark`. A page that stores its theme under another key needs `THEME_KEY=<key>`. A `SAME THEME` line on stderr means the dark capture is the light one: fix the key before judging the dark theme.
- **Below the first screen.** Pass `full` as the third argument for the whole page. Scroll-triggered reveals never fire in a capture, so the page comes out blank under the hero: every prototype exposes a `?static` switch that shows all content with motion off, and the capture uses it. Lazy images below the fold still come out empty: that is the capture, not the page.
- A tall viewport (a height of 3000) is not a full-page capture: it stretches every `100vh` section.

What the script works around, for a manual capture:
- Headless Chrome's `--window-size` lays out at 500px minimum and crops: use Playwright's `--viewport-size` (an iframe wrapper breaks on `X-Frame-Options`).
- CDNs and WAFs serve a 403/404 page or drop the CSS for a `HeadlessChrome` user agent: send the regular Chrome one.
- A capture of a page that scrolled (deep link) comes out blank: check the scroll landing with a same-origin iframe that reads `scrollY` and the target's `getBoundingClientRect().top`, dumped with `--dump-dom`.

Also check: no horizontal scroll, readable line length on wide screens, touch targets at least 44px, no hover-only interaction, reduced motion. Headless screenshots freeze animations: check motion in a real browser, or say it was not checked instead of claiming it works.

## Performance, on every prototype

- Libraries load with `defer`, and the main script runs on `DOMContentLoaded`: a plain inline script runs before deferred libraries and silently falls back to no-motion.
- The one or two font weights above the fold are preloaded (`<link rel="preload" as="font" crossorigin>`), self-hosted, `font-display: swap`.
- The LCP image (hero, first visible photo) gets `fetchpriority="high"` and is never lazy: lazy-loading it delays the LCP.
- Other images have `width`, `height` and `loading="lazy"`, webp cropped to their display ratio and sized for 2x display, EXIF stripped.
- No permanent `will-change`: each one pins a GPU layer, even when nothing moves.
- Infinite loops (CSS keyframes, `setInterval`, `repeat: -1` tweens) pause offscreen and in hidden tabs: an IntersectionObserver per section toggles a class that sets `animation-play-state: paused`, and JS loops check it or pause their tween.
- No CSS `transition` on `transform` for an element GSAP tweens: it lags every frame. Hover offsets go on the individual `translate`, `rotate` and `scale` properties, which compose with GSAP.
