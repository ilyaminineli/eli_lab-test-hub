# ELI_LAB Title Studio renderer

The browser and Python renderer share `render/title_presets.json`. Each preset is a composition recipe, not a synonym for colour or motion: it declares layout, display treatment, palette, title reveal and SVG defaults. Those dimensions can still be overridden individually.

## Default title

**Новогоднее Обращение / New Year Address — 2027**

The date input is ISO `2026-12-31`, automatically formatted as **令和8年12月31日**. The date is not entered as a manually typed era string.

The default artwork is `assets/logo/source/eli_lab-logo.svg`. Pass `--svg none` to disable it or a local SVG path to replace it.

## Presets

- `broadcast-slate` — centered event slate with a clean display.
- `jihanki-terminal` — left-aligned terminal slate with low-contrast framing, fine horizontal scanlines, a soft glass reflection and restrained vignette.
- `archive-plate` — asymmetric archive register with CRT finish.
- `identity-signal` — centered identity lockup using the Nonbinary palette.

## CLI

```bash
python render/title_render.py --scene new-year-address-2027
python render/title_render.py --scene new-year-address-2027 --preset jihanki-terminal
python render/title_render.py --scene new-year-address-2027 --preset archive-plate --palette nonbinary
python render/title_render.py --scene new-year-address-2027 --date-iso 2026-12-31 --aspect 4:3
python render/title_render.py --scene new-year-address-2027 --svg ./your-artwork.svg --svg-motion comet
python render/title_render.py --scene new-year-address-2027 --svg none
```

## Delivery

- 16:9: 1920 × 1080; 4:3: 1440 × 1080.
- 30 fps, 8 seconds and 240 frames by default.
- H.264 / yuv420p, no audio.
- JSON sidecar records ISO/Reiwa date, preset, composition, display treatment, palette and SVG settings.

## Countdown boundary

Countdown is not a title preset. It will have its own scene schema and renderer for target timestamps, local/fixed time source, pre-roll, timecode, duration, digit typography and loop policy. It can then reuse palettes, CRT display finishing and the export/encoding layer. The Countdown subsection in the UI is a scaffold only; the countdown renderer is not implemented yet.


## Countdown module

Countdown has its own scene and preset registry (`render/countdown_presets.json`) and shares the palette module (`render/studio_themes.py`). The first frame displays the configured lead-in; zero lands on a fixed second boundary and is held for the selected duration. An optional timezone-aware target timestamp is the intended zero instant; the lead-in determines the render start. The encoded clip is deterministic and independent of rendering speed or playback-clock drift.

```bash
python render/countdown_render.py --scene new-year-2027
python render/countdown_render.py --scene new-year-2027 --preset jihanki-terminal
python render/countdown_render.py --scene new-year-2027 --preset split-flap --aspect 9:16 --countdown-seconds 60
```


### Nonbinary palette

The nonbinary palette now uses the four flag colours in their established order: yellow (#FCF434), white (#FFFFFF), purple (#9C59D1), and black (#2C2C2C). The neutral-black ground, white title/digits, purple supporting type/glow, and yellow emphasis are paired with a restrained four-band registration mark. The mark is present in both browser previews and both export renderers; pixel-level checks protect the complete four-colour sequence.
