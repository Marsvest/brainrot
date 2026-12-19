<div align="center">

# ◎ Brainrot-Python · Satisfying Video Generator

**Free open-source generator of satisfying physics videos for the bottom half of TikTok, YouTube Shorts and Reels clips — rendered offline in Python.**
18 presets, one-click randomness, MP4 1080×1920 with synthesized sound — no registration, no browser, no watermarks.

*Based on [zalipalki](https://github.com/yurchik228336/zalipalki) by [yurchik228336](https://github.com/yurchik228336) — this fork adds an offline Python renderer of the same 18 presets.*

[![Open the original's live demo](https://img.shields.io/badge/▶_Live_demo-yurchik228336.github.io%2Fzalipalki-8b5cf6?style=for-the-badge)](https://yurchik228336.github.io/zalipalki/)

[![License: MIT](https://img.shields.io/badge/license-MIT-a78bfa.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/Marsvest/brainrot-python?style=social)](https://github.com/Marsvest/brainrot-python/stargazers)
![Python](https://img.shields.io/badge/Python-3.10+-3776ab?logo=python&logoColor=white)
![PIL](https://img.shields.io/badge/render-Pillow%20%2B%20numpy-8b5cf6)
![ffmpeg](https://img.shields.io/badge/mux-ffmpeg%20%2B%20libx264-3ddc84?logo=ffmpeg&logoColor=white)

![Demo: satisfying animations](docs/demo.gif)

</div>

## What it is

The «streamer on top, satisfying loop on bottom» format keeps viewers watching until the end of the clip. **Brainrot-Python** renders those **satisfying videos** for you: pick a preset, run it with a seed, and get a ready MP4 1080×1920 for CapCut, Premiere or DaVinci Resolve.

**This fork is the Python renderer.** The whole generator — physics, rendering, glow, particles, sound — is implemented in **Python + Pillow + numpy** and muxed to MP4 (H.264 + audio) via **ffmpeg**. No JavaScript is required to render: it is a pure offline CLI that runs anywhere Python runs, headless, faster than real time, with reproducible output for a given seed.

### This fork vs the original

| | Original: [zalipalki](https://github.com/yurchik228336/zalipalki) | This fork: **brainrot-python** (`main` branch) |
|---|---|---|
| Implementation | vanilla JS + Canvas 2D, Vite | Python + Pillow + numpy, MP4 via ffmpeg |
| Rendering | live in the browser, records in real time | offline CLI, faster than real time, headless |
| Interface | web UI: sliders, shareable links, favorites, PWA | every preset parameter is a CLI flag |
| Use it for | interactive tweaking, screenshots from the browser | batch rendering, CI, servers, scripted pipelines |
| Shared | the same 18 presets, the same physics (fixed 1/120 s step), the same params and seeded RNG — fidelity to the original is [measured per preset](#python-vs-js) | |

The original browser version ([`main` branch](https://github.com/yurchik228336/zalipalki/tree/main), [live demo](https://yurchik228336.github.io/zalipalki/)) is still the best place to play with sliders; this fork is what you use to actually render footage.

## 18 presets

| Category | Preset | What happens |
|---|---|---|
| 🌀 Rings & bounces | **Ring Escape** | A ball punches through rotating rings one by one, each ring shatters into shards |
| | **Ball in Rings (ours)** | A character ball with googly eyes bounces off rainbow rings, every hit is a note |
| | **Comet in Rings** | A comet smashes ring segments; a bullseye in the center sets the comet on fire |
| | **Growing Ball** | A ball inside a spinning polygon grows with every hit until it pops |
| 🧬 Multiplication | **Breeder Traps** | Two traps spin toward each other; the trapped ball keeps multiplying |
| | **Spike Shaft** | Shapes float between spikes, escaping through an exit spawns two new ones on top |
| | **Multipliers x1–x4** | Balls pour into swinging chutes, xN gates split each ball into N |
| | **Plinko** | A Galton board with multiplier slots and a live histogram |
| | **Chain Reaction** | Every ball that escapes the circle becomes two new ones |
| ⚔️ Battles & destruction | **Smasher** | A wrecking ball carves through a mosaic of thousands of balls |
| | **Laser Battles** | Balls with orbital cannons fire lasers until one survivor is left |
| | **Marble Race** | Colored marbles race through spinning blades to the finish, winners' podium |
| | **Paint Battle** | Pong Wars: balls capture enemy-colored cells, the territory wobbles |
| 🌈 Hypnosis & drawing | **Neon Kaleidoscope** | Balls draw neon lines with symmetry — a mandala emerges |
| | **Spirograph** | Spirograph, harmonograph and rose patterns drawn by a glowing pen |
| | **Pendulum Wave** | Pendulums spread into a snake and converge back into a line |
| | **Hourglass** | Colored sand settles in layers, the clock flips over |
| | **DVD Logo** | The logo that (eventually!) hits the corner |

Every preset has 8–17 settings (sliders, colors, toggles, dropdowns) — each one exposed as a CLI flag.

## Features

- 🎬 **Offline MP4 rendering** 1080×1920 (any `--res`), 30 or 60 fps, any duration, H.264 + synthesized sound via ffmpeg. Frame area: full, square, or bottom-half only 1080×960.
- 🌱 **Seeds**: the same «preset + parameters + seed» always render the exact same video — pixel for pixel, run after run (text needs the fonts from `fetch_fonts.py`; without them the fallback font differs between machines).
- 🔊 **Sound** synthesized on the fly (impacts, notes) and muxed into the MP4; `--no-sound` to opt out.
- ⛶ Every preset parameter is a **CLI flag** (`--gravity`, `--palette`, `--ballR`…) — easy to script and batch.
- ✨ Glow (bloom), particles, trails, screen shake, 4 backgrounds, counters and a title overlay.
- 🖼️ **Super-sampling** (`--ss 2/3`) for anti-aliased edges, faster than real time on a laptop CPU.
- 🐍 Pure **Python + Pillow + numpy**: no Node, no browser, no GPU required. CI-friendly.

## Quick start

```bash
git clone https://github.com/Marsvest/brainrot-python.git
cd brainrot-python
pip install -r requirements.txt
python fetch_fonts.py                              # Inter/Unbounded fonts as on the website (otherwise text falls back to Arial)
python main.py plinko --seed 42 --seconds 10       # → zalip_plinko_42.mp4
python render_all.py                               # render every preset into renders/
python test_smoke.py                               # self-check: determinism, frame, sound, mp4
```

ffmpeg must be in `PATH` (only for muxing audio/video; frames are drawn by Pillow).

### CLI flags

```bash
python main.py <preset> [flags]
```

| Flag | Meaning |
|---|---|
| `--seed N` | RNG seed (same seed = same video) |
| `--seconds`, `--fps` | duration in seconds, frame rate |
| `--res WxH` | resolution (default `1080x1920`) |
| `--ss 1..3` | super-sampling anti-aliasing (1 fast, 2–3 pretty) |
| `--crop full\|square\|half` | frame area |
| `--glow 0..1`, `--bg black\|violet\|space\|grid` | bloom strength, background |
| `--title TEXT`, `--counters` | title overlay, preset counters |
| `--sim X` | simulation speed multiplier |
| `--no-sound`, `--out FILE` | mute, output path (`zalip_<preset>_<seed>.mp4` by default) |

Every preset's own settings are flags too — `python main.py plinko --help` lists them.

## Python vs JS

The Python renderer reproduces the browser original 1:1: same physics (fixed 1/120 s step), same RNG, same glow and compositing math as Canvas 2D. All 18 presets are ported.

The difference is the share of frame pixels (in %) where the Python render deviates from the JS one by more than 24/255 in any color channel. Measurement: identical seed 42, 10 seconds (300 frames at 30 fps), tool: `compare/compare.py` (captures the JS version from a headless browser with the same physics steps).

| Preset | Mean difference, % | Max difference, % |
|---|---|---|
| Chain Reaction | 0.00 | 0.00 |
| Ring Escape | 0.00 | 0.02 |
| Ball in Rings (ours) | 0.01 | 0.04 |
| Breeder Traps | 0.06 | 0.26 |
| Paint Battle | 0.07 | 0.07 |
| Spike Shaft | 0.15 | 0.15 |
| Growing Ball | 0.15 | 0.37 |
| Plinko | 0.20 | 0.22 |
| Spirograph | 0.23 | 0.46 |
| Laser Battles | 0.26 | 0.59 |
| Hourglass | 0.42 | 0.50 |
| Pendulum Wave | 0.50 | 2.32 |
| DVD Logo | 0.57 | 0.90 |
| Comet in Rings | 0.58 | 0.86 |
| Multipliers x1–x4 | 0.63 | 1.89 |
| Neon Kaleidoscope | 2.06 | 3.09 |
| Smasher | 2.27 | 4.76 |
| Marble Race | 3.33 | 9.03 |
| **Average across all presets** | **0.64** | **9.03** |

The max is the worst frame out of 300; frames are compared raw (PNG straight from both renderers — no video compression in the loop). 14 of the 18 presets stay under 1 % even on their worst frame. The remaining gap is concentrated in five presets: Marble Race (9.03), Smasher (4.76), Neon Kaleidoscope (3.09), Pendulum Wave (2.32), Multipliers (1.89). Marble Race start order comes from `sort()` with a random comparator; the exact V8 path (natural run + binary insertion for short arrays) is reproduced in Python and verified against node traces, so its remaining difference is drift after the start, not coloring. Screen shake in the harness is pinned to the same seed as the Python port — otherwise shake frames diverge entirely.

## How to add your own preset

Each preset is a Python module in `presets/` with a single interface:

```python
from engine.stage import Sim

def create(params, api):          # api: rng, cx, cy, fx (particles), shake(), sound()
    sim = Sim()

    def step(dt):                 # physics, fixed 1/120 s step
        ...

    def render(g):                # draw in world coordinates 1080×1920
        ...

    sim.step, sim.render = step, render
    sim.stats = lambda: [('Balls', 42)]
    return sim                    # sim.finished = True → auto-restart

PRESET = {
    'id': 'my-preset',
    'title': 'My preset',
    'desc': 'Short description',
    'params': [
        {'key': 'speed', 'label': 'Speed', 'type': 'range', 'min': 0, 'max': 100, 'step': 1, 'def': 50, 'rand': [20, 80]},
        {'key': 'color', 'label': 'Color', 'type': 'color', 'def': '#8b5cf6'},
        {'key': 'trail', 'label': 'Trail', 'type': 'toggle', 'def': True},
        {'key': 'shape', 'label': 'Shape', 'type': 'select', 'def': 'a', 'options': [['a', 'Circle'], ['b', 'Square']]},
        {'key': 'label', 'label': 'Text', 'type': 'text', 'def': 'DVD'},
    ],
    'create': create,
}
```

Add it to `presets/__init__.py` — CLI flags, seeding, sound and rendering are wired up automatically.

```
engine/      stage.py (loop, background, glow, overlays), physics, fx (particles),
             audio (synthesis), rng, color, params (defaults, seeded random), render (MP4 muxing)
presets/     one module per preset + shared ring_core.py and seg_ring.py
main.py      CLI entry point
render_all.py / test_smoke.py / fetch_fonts.py
compare/     JS vs Python frame-by-frame comparison harness (dev tool, not required to render)
```

## License

[MIT](LICENSE) — use it, fork it, put the footage in your videos as much as you like, including monetized ones.
© [yurchik228336](https://github.com/yurchik228336) (original) & [Marsvest](https://github.com/Marsvest) (Python port).

**Keywords:** satisfying video generator, satisfying physics simulation, brainrot gameplay alternative, split screen background, tiktok bottom video, bottom half of split clips, physics balls, ball in rings, content farm, Python video rendering, Pillow, ffmpeg, TikTok, YouTube Shorts, Reels.
