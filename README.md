# claude-animation

Draw any subject as an animated SVG in the hand-drawn illustration style used on claude.com and anthropic.com: thick black marker line, loose terracotta/sand fills, hands, frame-by-frame boil at 12 fps. Pure Python 3 standard library; output is a self-contained looping SVG (CSS step animation, no JavaScript).

Unofficial. Not affiliated with or endorsed by Anthropic. The style parameters were measured from publicly served animation files; none of those files are included here (`ref_lotties.txt` lists their URLs).

```bash
python3 scripts/claude_anim.py spec.json out      # out/anim.svg, out/final.svg, out/frames/
python3 examples/idea_bulb.py out_bulb            # example: lightbulb "idea" animation
```

## Examples

| | |
|---|---|
| ![hand hold](examples/gifs/hand_hold.gif) | ![gears](examples/gifs/gears.gif) |
| `hand_hold` cycle | `gears` cycle |
| ![code window](examples/gifs/window_code.gif) | ![node web](examples/gifs/node_web.gif) |
| `window_code` cycle | `node_web` + `hand_reach` |
| ![idea bulb](examples/gifs/idea_bulb.gif) | |
| custom subject: `examples/idea_bulb.py` | |

Rebuild them with `python3 examples/specs.py` (needs `rsvg-convert` and `ffmpeg`). The GIFs are previews; the real output is the vector `anim.svg`.

`SKILL.md` documents the look, the spec format, presets (hands, node web, code window, gears, cloud), state cycles and how to compare against the real references (`scripts/lottie2svg.py`, `scripts/compare.py`). It is also a Claude Code skill: copy this folder to `~/.claude/skills/claude-animation`.

Requires `rsvg-convert` and ImageMagick only for the comparison tools.
