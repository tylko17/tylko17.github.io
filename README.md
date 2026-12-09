# Portfolio site

A one page portfolio design for Luke Bula, physics and computer science student at Yale University.

The page is a single screen with a framed box. Inside the box, a plot of the Lorenz attractor evolves slowly over time. The border around the box is a cloud chamber: particle tracks streak through it, then spread into wisps, drift and fade. The mouse cursor acts as a radioactive source.

The projects sit in the right column, one at a time. The project in focus is large and centred, with its date / category / role line under it. The others stack above and below, smaller, fainter and slightly blurred. Scrolling, arrow keys, Page Up/Down, Home/End, swipes and clicking a faded project move the focus. The page itself never scrolls.

The page has a light and a dark theme, switched with the `LIGHT / DARK` toggle in the bottom right corner:

| Theme | Look |
|-------|------|
| Light | White page, dark blue text, line and dots |
| Dark | Navy page, pale blue text, line and dots |

On a first visit the page follows the visitor's system light/dark setting. Once they use the switch, their choice is saved in `localStorage` and used on later visits.

## Run it

No build step and no dependencies. Open `index.html` in a browser. The only outside request is the JetBrains Mono font from Google Fonts.

## How it works

- **Lorenz plot:** about 140,000 points on the Lorenz attractor (sigma 10, rho 28, beta 8/3). Every frame each point is advanced three fourth order Runge-Kutta steps with coefficients that drift slowly over time, so the shape breathes. This runs on the GPU in a WebGL vertex shader, so the page holds 60 fps. Each point is a small antialiased square (1.2px in light, 0.9px in dark). Browsers without WebGL fall back to the original canvas 2D drawing, which is much slower.
- **Mouse interaction:** this follows Bruno Imbrizi's [Interactive Particles with Three.js](https://tympanus.net/codrops/2019/01/17/interactive-particles-with-three-js/) (Codrops, 2019). The cursor paints a soft trail into a small offscreen canvas, the "touch texture", which is 64px tall and covers the whole plot. Each trail point is a white radial gradient. It grows over the first 30% of its 2s life and fades over the rest (easeOutSine both ways), and it is fainter when the mouse moves slowly. Fast moves are filled in, so the trail stays continuous. Each frame the texture is uploaded to WebGL, and the vertex shader reads it under every dot. Each dot then moves by that amount along its own random angle, times its own random strength, which wanders slowly over time. The tutorial also pushes particles toward the camera. This plot is flat, so that shows up as the dots growing, up to 4x. The result is a glittering cloud along the path that drifts back together as the trail fades. The tuning values are in `TOUCH` at the top of the script: `radius`, `scatter`, `depth`, `life` and `speed`. It is off for touch, with reduced motion turned on, in the canvas 2D fallback, and on GPUs that can't read textures in a vertex shader.
- **Cloud chamber:** each particle leaves a line of tiny droplets that appears at once, then spreads (diffusion), curls into wisps (a travelling wave along the track), drifts on a slowly turning air current, and fades over about 2 seconds. There are three kinds of track: alpha particles (short, thick, straight, sometimes kinked at the end), beta particles (thin electrons that scatter more as they slow), and cosmic-ray muons (long and straight, sometimes with a curly delta ray off the side). The mouse cursor sprays alphas like a source held to the chamber, and a click or tap releases a burst. Rates, lifetimes and opacities are in the `TRACKS` table at the top of the script. Tracks only spawn in the border, and droplets hidden under the box are skipped.
- **Project scroller:** the `FocusScroller` class. The focused project's index is the only state. A spring (stiffness 160, damping 24, mass 1.5, with the pull ramping in over 120ms) moves a continuous position toward it, and each project's offset, scale, opacity and blur come from its distance to that position. Only `transform`, `opacity` and `filter` change, so it holds 60fps. One trackpad swipe is one step. Its scrolling has to add up to 8px, then the rest of that swipe, including its momentum, is ignored until it pauses, changes direction, or (after a 300ms lock) suddenly strengthens again. That last case catches a new swipe started while the old one is still coasting. Each mouse wheel notch is one step, with at most one step per 120ms. These values were loosened on 2026-11-25 because the scroller felt insensitive. They were checked against simulated trackpad and wheel input: tiny nudges, quick repeated swipes and fast notches all register, while jittery or long momentum from a single swipe still counts once. At either end it bounces a few px instead of looping. While a project moves, the cloud chamber drifts up to 6px with it and the Lorenz plot half as far. The meta line fades in 120ms after the title lands. With reduced motion turned on, it fades out and back in instead. All the tuning values are in `SCROLLER` at the top of `index.html`.
- **Border:** the width of the border around the box is the `--frame` CSS variable (`clamp(24px, 4.5vw, 72px)`). Making it much wider squeezes the two text columns, so long project titles may wrap.
- **Theme colours:** the CSS colours are custom properties on `[data-theme]` at the top of the stylesheet. The canvas colours are in the `THEMES` table at the top of the script.
- **Performance:** the animations pause when the page is hidden or scrolled out of view. The starting points are computed once on load (`base()`), which can cause a short pause on slow phones.

## Project pages

Each project has its own page in `projects/`: `jwst-forbush.html`, `skateboarding-humanoid.html`, `symmetry-fuzzer.html` and `graph-intuition.html`. They share `assets/site.css` and `assets/site.js` and use the same colours, type, hairline frame and LIGHT / DARK switch as the home page. The theme choice carries across pages. Unlike the home page, they scroll. The frame stays fixed and the content scrolls under it.

- **Layout:** a large title and a one-paragraph summary with a facts list (year, field, role, status, tools), then a hero picture, three key numbers, and sections with a sticky label on the left and text on the right. Each page ends with a link to the next project. The top bar has Previous / Next, and the left and right arrow keys page between projects.
- **Opening a project:** clicking the focused title on the home page morphs it into the project page's title (a cross-document view transition, in Chrome 126+ and Safari 18.2+, over http only). Elsewhere the page plays its own entrance instead, with the title lines rising out of masks. Project pages link back to `index.html#slug`, which opens the home page with that project in focus.
- **Charts** are SVGs drawn from the real project data by `tools/make_figures.py`, which writes `assets/figures.js` (full charts) and `assets/previews.js` (small versions for the hover preview). They use `currentColor`, so they follow the theme. To regenerate them after new results: `~/Projects/jwst-forbush/.venv/bin/python tools/make_figures.py`.
- **Media** is in `assets/media/`. The JWST hero is a real hit map rendered from a raw NIRSpec ramp (12 May 2024), in a light and a dark version. Matplotlib figures sit on a white plate in both themes.
- **Pictures (added 2026-11-27):** each section now has photos, renders or diagrams. Outside images are from Wikimedia Commons (NASA, ESA, NOAA and other public-domain, CC0, CC BY and CC BY-SA files), and every caption ends with a credit line (`<small class="cr">`) naming the author and license. Keep those lines if you reuse an image. The renders come from the real project files: the skateboard from `~/Projects/kickflip/assets/board.xml`, the push video and filmstrip from `media/push_v3_it300.mp4`, and the fuzzer scenes from `~/Projects/symmetry-fuzzer` results and bug-report candidates. The scripts that made them are not in this repo. Rows of two or three pictures use `<div class="row">` inside a `.media` figure (`style="--n: 3"` for three; `row keep` stays side by side on phones), each with a `.tag` label under it. The graph page's transcript panel is `.trace`, and its two inline SVG diagrams (the L3 pair, Mantel's threshold) are written straight into the HTML, not in `figures.js`. The pages before this change are in `../backups-pre-pictures/`.
- **Empty slots:** figures with class `slot` are placeholders that describe what should go there, such as a render or a side-by-side video. To fill one, replace the `.slot` figure's `<p class="slot-label">` with an `<img>` or `<video data-loop>` and drop the `slot` class. Videos with `data-loop` play muted while on screen and get a Play/Pause button.

## Hover preview

On the home page, hovering a project title with a mouse opens a card to the left of the title: a picture, a one-line summary and a short line of facts. It wipes open from the top, eases after the cursor (`PEEK.lerp`), and leans slightly as it moves (`PEEK.tilt`). Moving straight from one title to another cross-fades the contents. The card's contents come from `summary`, `stat` and `preview` in `PROJECTS`. It is off on touch screens and in the narrow layout, and with reduced motion it fades instead.

## Placeholders

The projects are the `PROJECTS` array at the top of `index.html` (title, date, category, role, link). The four entries are real and link to their pages in `projects/`. Public repository links are not on the pages yet, because none of the repos is public. The contact line `[EMAIL] / GITHUB / RESUME` is still a placeholder. Titles up to about 23 characters fit on one line at 1440px; longer ones wrap. The scroller works with any number of projects.

## Source

`src/` holds the original design files (`.dc.html`) exported from the design canvas, one light and one dark. `index.html` is those designs converted to plain HTML and merged into one page.
