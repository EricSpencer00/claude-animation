---
name: claude-animation
description: Draw anything as an animated SVG in Anthropic's hand-drawn illustration style (thick black marker line, loose terracotta/sand fills, hands, frame-by-frame boil at 12 fps) like the animated art on claude.com and anthropic.com. Use when asked for a Claude/Anthropic-style animation, illustration, icon, hero art, or "that orange hand-drawn animation" for any subject.
---

# Claude-style hand-drawn animation

Anthropic's animated art is Lottie, 1200x1200, 12 fps, two layers per file: a **Mark** layer (ink line) and a **Shape** layer (flat colour). Every frame is a separate hand-made drawing, so the line boils. `scripts/claude_anim.py` reproduces that in plain SVG.

## The look (measured from the real files, re-verified)
- Ink `#141413`, 21-22 px on a 1200 canvas (p10-p90 18-26 px: slight pressure swell, NO taper to points). Round ends. Edges are smooth with ~1 px wobble; never a clean vector stroke, never ragged.
- Fills: sand `#E3DACC`, terracotta `#D97757`, sage `#DEDCD1`. Background `#FAF9F5`. Fills are registered to the line (the fill runs to the line centre and sits under it), offset only by the boil. A hole in a fill (gear hub) is bg colour.
- Terracotta can be the subject drawn as coloured shapes with no ink: nodes are ~130 px blobs (r 62-72), links ~22-28 px; ink is reserved for the hand.
- Hands are single long outlines: palm as a box (open at the top), fingers as long narrow U loops, thumb a separate stroke. Traced centrelines live in `scripts/hands.json`.
- Composition: the subject fills ~70% of the canvas (x 190-1010), centred. One object plus a hand.
- Motion: real files start fully drawn (no stroke draw-on), then loop a state cycle (square lifts and returns, `</>` types `<o o_>` and back, gears turn, pupil moves) with every frame redrawn. Boil is per frame (12 distinct drawings/s, mean frame diff ~1.5/255); the eye hand boils on twos. Only the hero starts blank: hand and dot appear, links extend, web forms (full hexagon variant mid-loop). The generator default is therefore: no draw-on (`draw` 0), 12 boil variants on ones (`twos:true` for twos), fills static in shape. Set `draw` (e.g. 0.8) only for a build-in.
- Measured cycles (12 fps, one drawing per frame, held poses on twos): hand_hold 44 frames (square lifts and tilts to ~15 deg over 0.5 s, snaps upright, swings to ~43-50 deg diamond, rides to the thumb while the palm slides ~180 px left and 60 down, then returns; palm also tilts ~9 deg); window_code 45 frames (frame widens ~165 px, `</>` spreads to `<[]o_>` in 6 frames, holds 14, folds back in 5, holds 19); gears 6 deg/frame, big clockwise, small counter-clockwise, 8 teeth each (180 deg = 4 pitches, so 30 frames loop seamlessly).
- Files: 0c1eeddc = gear pair, 029933bf = browser window `</>`, 9611ad6a = hand + square + circle, 9a5314e8 = eye in hand, fde70f00 = hero (2160 canvas, 14 s).

## Use
```bash
python3 ~/.claude/skills/claude-animation/scripts/claude_anim.py spec.json OUT
```
Outputs `OUT/anim.svg` (self-contained, scales to its container, CSS step animation at 12 fps, loops; ~200-450 KB), `OUT/final.svg` (static), `OUT/frames/f###.svg`. Spec:
```json
{"seed":3,"draw":0,"hold":3.2,"boil":12,"items":[
 {"t":"preset","name":"node_web"},
 {"t":"preset","name":"hand_reach"},
 {"t":"stroke","d":"M100 100 L400 120 C500 130 600 200 700 180","w":1.0,"c":"ink","at":0.2},
 {"t":"fill","d":"M200 200 L500 200 L500 400 L200 400 Z","c":"sand"}]}
```
- `stroke`: `d` is an SVG path string or a point list; `w` width multiplier (1.0 = 21 px; links 1.05); `c` ink/clay/sand/sage; `at` start 0-1 within draw-on (default: sequential).
- `fill`: same `d`; `c` (sand/clay/sage/bg); `dx`,`dy` offset (default 0); `scale` (1.0). Fills draw under all ink.
- Presets (defaults reproduce the real art's layout at x=y=600,k=1): `hand_hold` (hand + square + circle link), `hand_eye`, `hand_reach` + `node_web` (hero pair), `window_code`, `gears` (pair), `gear` (r, teeth, fill, rot), `cloud`; all take `x y k` and `flip`. Scene options: `draw`, `hold`, `boil`, `twos`, `wobble`, `ink`, `bg` ("" = transparent).
- Cycles: add `"cycle": true` to a preset item (`hand_hold`, `window_code`, `gears`) and the scene loops that preset's measured state cycle (`preset.n` frames; `draw`/`hold` are ignored). Several cycling presets share the loop (shortest repeats). In Python: `Scene().cycle(PRESETS['gears'], x=.., y=.., k=..)`; a preset takes `pose=i` to draw frame i. Cycling scenes stay under ~470 KB.
- Python: `from claude_anim import Scene, circle, rect, spline, arc, path, PRESETS`; `Scene(...).stroke(pts, w, color=)`, `.fill(pts, color)`, `.add(preset, x=, y=, k=)`, `.write(out)`.
- Build any subject from `rect/circle/arc/spline/path` strokes + 1-2 fills. Compose icon-sized subjects in the centre 60% of the canvas.

## Rules
1. Drawn lines only: no clean geometric strokes, no emoji, no text except what the subject needs (`</>`, `?` drawn as strokes).
2. Max 3 colours in a scene: ink + one fill colour (+ clay accent).
3. Verify before delivering: render `final.svg` and several `frames/` with `rsvg-convert -w 600 -b '#FAF9F5'`, view them, and run `scripts/compare.py` against a real reference (below). Fix the generator parameters, not single frames.

## Compare against the real thing
`ref_lotties.txt` lists the real Lottie files (claude.com / anthropic.com). `scripts/lottie2svg.py file.json OUT` converts one to frames; `scripts/compare.py OUR_OUT REF_OUT sheet.png` builds a side-by-side sheet (start, draw-on, hold, boil frames). Convert the references yourself to see them; they are not bundled.
