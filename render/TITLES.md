# ELI_LAB Title Studio renderer

The title compositor combines typography, Japanese date metadata and an optional SVG artwork layer.

## Default title

**Новогоднее Обращение / New Year Address — 2027**

Upper caption: **令和8年12月31日** (date only, Reiwa 8).

## Install

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
```

## Render

Title only:

```bash
python render/title_render.py --scene new-year-address-2027
```

Built-in ELI_LAB logo:

```bash
python render/title_render.py --scene new-year-address-2027 --title-ru "Новогоднее Обращение" --title-en "New Year Address" --year 2027 --date "令和8年12月31日" --svg eli_lab --svg-motion trace
```

Custom SVG:

```bash
python render/title_render.py --scene new-year-address-2027 --svg ./your-artwork.svg --svg-motion comet
```

## Output formats

- 16:9 — 1920×1080
- 4:3 — 1440×1080
- 30 fps, 8 seconds, H.264/yuv420p, no audio by default.

```bash
python render/title_render.py --scene new-year-address-2027 --aspect 4:3 --palette oxide --svg eli_lab --svg-motion orbit
```

## Palettes

signal, paper, oxide, mono, cobalt, amber.

## Motion presets

SVG animation shares the nine names and roles of the standalone ELI_LAB logo renderer:

lock, trace, phase, drift, orbit, comet, raster, fragment, cascade.

Title-text reveals remain independent: signal, trace, raster, orbit.

The SVG importer removes scripts, event handlers and external resource references before rendering.
Output MP4 names include aspect, palette and artwork variants; JSON sidecars record render settings.
