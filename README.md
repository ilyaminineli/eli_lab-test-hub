# ELI_LAB — Title Studio

One title composition workspace for typography, date metadata and SVG artwork.
The former ELI_LAB logo renderer's nine motion presets are available as the SVG layer's animation system.

## Title scene

First scene: **Новогоднее Обращение / New Year Address — 2027**.
Upper caption: **令和8年12月31日** (Reiwa 8 / 31 December 2026).
The main title year remains Gregorian 2027.

## Homepage controls

- Russian and English title text, title year and Reiwa date.
- 16:9 (1920×1080) and 4:3 (1440×1080) composition.
- Six palettes: Signal, Paper, Oxide, Monochrome, Cobalt and Amber.
- Four title-text reveals.
- SVG layer: none, built-in ELI_LAB logo, or custom SVG upload.
- Nine SVG motion presets: Vector Lock, Trace Reveal, Phase Shift, Signal Drift, Orbit Trace, Comet Trace, Raster Etch, Fragment Pulse and Cascade Trace.
- SVG scale control.

Uploaded SVGs are checked and stripped of scripts, event handlers and external references before preview. Keep the original SVG locally to pass it to the command-line renderer.

## Install

From repository root:

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
```

## Render title only

```bash
python render/title_render.py --scene new-year-address-2027
```

## Render with built-in logo or custom SVG

```bash
python render/title_render.py --scene new-year-address-2027 --title-ru "Новогоднее Обращение" --title-en "New Year Address" --year 2027 --date "令和8年12月31日" --svg eli_lab --svg-motion trace
python render/title_render.py --scene new-year-address-2027 --svg ./your-artwork.svg --svg-motion comet
```

## Aspect and palette variants

```bash
python render/title_render.py --scene new-year-address-2027 --aspect 16:9 --palette signal
python render/title_render.py --scene new-year-address-2027 --aspect 4:3 --palette oxide --svg eli_lab --svg-motion orbit
```

Palettes: signal, paper, oxide, mono, cobalt, amber.
SVG motions: lock, trace, phase, drift, orbit, comet, raster, fragment, cascade.

The renderer writes an H.264 MP4 and JSON delivery sidecar under renders/titles.
The encoded frame count is padded to exactly match duration and FPS.
See render/TITLES.md for delivery details.

## Original logo renderer

The standalone logo-motion command remains available:

```bash
python render/render.py --mode new
python render/render.py --mode all
```

It imports the same SVG motion preset registry as Title Studio.
