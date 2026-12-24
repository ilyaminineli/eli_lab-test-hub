# eli_lab Title Studio renderer

The browser and Python renderer share `render/title_presets.json`. Each preset is a composition recipe, not a synonym for colour or motion: it declares layout, display treatment, palette, title reveal and SVG defaults. Those dimensions can still be overridden individually. All presets now receive the same restrained analogue finish: fine grain, gate weave, dust, vertical scratches, corner registration marks, film perforation windows, frame-edge ticks, a moving exposure line and a low-level light leak. CRT presets retain their additional scanlines, glass reflection and vignette.

## Default title

**Новогоднее Обращение / New Year Address — 2027**

The date input is ISO `2026-12-31`, automatically formatted as **令和8年12月31日**. The date is not entered as a manually typed era string.

The default artwork is `assets/logo/source/eli_lab-logo.svg`. Pass `--svg none` to disable it or a local SVG path to replace it.

## Presets

- `broadcast-slate` — centered event slate with a clean analogue finish.
- `jihanki-terminal` — left-aligned terminal slate with low-contrast framing, fine horizontal scanlines, a soft glass reflection and restrained vignette.
- `archive-plate` — asymmetric archive register with CRT finish.
- `identity-signal` — centered identity lockup using the Nonbinary palette.
- `new-year-jihanki` — amber terminal composition with raster title and SVG exposure.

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
- Browser preview: direct 30 fps WebM export.
- Analogue film transport details are applied in both browser and CLI renders: perforation windows, fine edge ticks, a travelling exposure line and a restrained exposure pulse.
- CLI master: H.264 / yuv420p MP4, no audio.
- Browser frame capture is stepped at exact frame intervals with explicit video-frame requests where supported; the encoder receives a fixed frame count.
- JSON sidecar records ISO/Reiwa date, preset, composition, display treatment, palette and SVG settings.

## Countdown relationship

Countdown has its own scene and preset registry and renderer. It shares the palette language and analogue finishing approach without being forced into the title schema.

## Countdown module

Countdown has its own scene and preset registry (`render/countdown_presets.json`) and shares the palette module (`render/studio_themes.py`). The first frame displays the configured lead-in; zero lands on a fixed second boundary and is held for the selected duration. An optional timezone-aware target timestamp is the intended zero instant; the lead-in determines the render start. The encoded clip is deterministic and independent of rendering speed or playback-clock drift. The browser also provides a direct silent WebM export of the complete intro, countdown, zero hold and outro at the selected frame rate. Browser WebM is capped at ten minutes; use the CLI MP4 renderer for longer sequences.

```bash
python render/countdown_render.py --scene new-year-2027
python render/countdown_render.py --scene new-year-2027 --preset jihanki-terminal
python render/countdown_render.py --scene new-year-2027 --preset split-flap --aspect 9:16 --countdown-seconds 60
python render/countdown_render.py --scene new-year-2027 --preset new-year-jihanki --countdown-seconds 120
```

### Nonbinary palette

The palette is treated as a compositional system rather than a literal flag stripe: charcoal-black ground and recessed panels, white primary information, purple ambient light and secondary labels, and yellow signal accents. Yellow is the signal accent, white carries primary information, purple is reserved for restrained ambient and secondary detail, and charcoal-black anchors the frame. The purple glow is deliberately subdued; the colours are not forced into a decorative bar.

### Analog countdowns

The Countdown preset registry includes broadcast, classic dial, and New Year / JIHANKI analog clocks. The dial uses three hands to represent remaining hours, minutes and seconds, with an elapsed-time arc around the face. The Japanese-era target timestamp is larger and includes the weekday and local time. The progress line includes a moving gain marker.

Custom durations can be typed as seconds, MM:SS or HH:MM:SS. **SAVE CUSTOM RANGE** stores up to twelve quick ranges in the browser's local storage.
