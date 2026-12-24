# ELI_LAB — Modular Motion Studio

Local-first render workspace with independent **Titles**, **Logo**, **Countdown**, **Scenes**, and **Texts** sections.

## Sections

- **Titles** — bilingual event title compositions, calendar date input, built-in/custom SVG artwork, aspect ratios, palettes, composition presets and title/vector motion. Every preset now shares the analogue film finish: gate weave, grain, moving dust, fine scratches, registration marks and a restrained light leak. The browser preview exports deterministic 8-second WebM clips directly; the CLI renderer encodes H.264 MP4. Both receive the same expanded film-transport finish: perforation windows, frame-edge ticks, moving exposure line, gate weave, grain, dust and light leak.
- **Logo** — original six-part identity animation and nine vector-motion directions, now matched to the studio's analogue film language with grain, gate weave, dust, scratches, perforations, calibration ticks and a travelling exposure line. The original SVG geometry is preserved. Its standalone renderer remains available.
- **Countdown** — a deterministic New Year / custom countdown renderer with analog clock presets, timezone-aware Japanese date labels, and an evolving 25-second fireworks finale for the New Year / JIHANKI Clock preset.
- **Scenes** — an independent background-scene library for the spoken New Year address: five main-speech compositions, three place interludes, ten personalized environments, eight atmospheric intercuts, and ten new art / insert / pass-by plates. All 36 scenes are text-free and retain their original geometric compositions. Their motion is phase-locked to the selected loop period, with snowfall, low fog, drifting dust, light leaks, gate weave, registration drift and muted print colours. The selector is grouped by speech, places, personal greetings, intercuts and art inserts. New plates include a ceramic kiln, exhibition relief wall, edit-suite timeline, night bus, rooftop panorama, print room, instrument table, winter road, ferry deck and train-window landscape. The browser renderer exports 1920 × 1080 / 30 fps WebM clips from 2 seconds up to one hour; the selected duration is also the seamless loop period.
- **Texts** — an independent typographic insert desk with three editable tracks (kicker, primary and secondary), five compositions, six reveal behaviours, scene-plate or matte backgrounds, alignment, scale, vertical placement and grain controls. A five-layout speech comparison loads the same New Year lines — “Happy New Year, my friends.” and “あけましておめでとうございます” — into Archive, Center, Terminal, Lower Third and Caption compositions. It exports clean 1920 × 1080 / 30 fps WebM clips up to 120 seconds. See [render/TEXTS.md](render/TEXTS.md).

## Preset architecture

The canonical registry is `render/title_presets.json`, shared by the browser UI and Python renderer. A preset describes composition layout, screen treatment, palette, title motion and SVG defaults. Palette and motion remain independently overrideable.

| Preset                 | Composition                       | Display                                           |
| ---------------------- | --------------------------------- | ------------------------------------------------- |
| Broadcast / Center     | Centered event slate              | Analogue film finish                              |
| JIHANKI CRT / Terminal | Asymmetric terminal slate         | Analogue finish + scanlines, reflection, vignette |
| Archive Plate          | Archive-oriented asymmetric plate | CRT                                               |
| Identity Signal        | Centered identity lockup          | Analogue finish, Nonbinary palette                |
| New Year / JIHANKI     | Terminal New Year composition     | Amber CRT + analogue finish                       |

The Nonbinary palette uses yellow as the signal accent, white for primary information, purple as restrained ambient/secondary colour, and charcoal-black for the ground. It avoids a literal flag stripe and keeps the purple glow controlled.

## Default title

**Новогоднее Обращение / New Year Address — 2027**

The calendar value is ISO `2026-12-31` and is formatted automatically as **令和8年12月31日**. The browser uses a date input; the command-line renderer accepts `--date-iso YYYY-MM-DD`.

The ELI_LAB SVG at `assets/logo/source/eli_lab-logo.svg` is the default artwork. Use `--svg none` to disable it or pass a local SVG path for custom artwork.

## Local use

Install:

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Run the local UI from the repository root:

```bash
python -m http.server 8000
```

Open `http://127.0.0.1:8000`. A hosted Pages deployment is not part of the render workflow.

## Rendering

```bash
# Default 16:9 title with the ELI_LAB logo
python render/title_render.py --scene new-year-address-2027

# JIHANKI CRT title treatment
python render/title_render.py --scene new-year-address-2027 --preset jihanki-terminal

# Nonbinary palette with archive composition
python render/title_render.py --scene new-year-address-2027 --preset archive-plate --palette nonbinary

# 4:3 title and built-in logo
python render/title_render.py --scene new-year-address-2027 --aspect 4:3 --svg eli_lab --svg-motion orbit

# Custom or disabled artwork
python render/title_render.py --scene new-year-address-2027 --svg ./your-artwork.svg --svg-motion comet
python render/title_render.py --scene new-year-address-2027 --svg none
```

Default output is H.264/yuv420p, 30 fps, 8 seconds / 240 frames, with a JSON delivery sidecar under `renders/titles`.

## Checks

```bash
python render/check_title_studio.py
python render/check_title_presets.py
python render/test_svg_sanitizer.py
python render/check_preview.py
```

See `render/TITLES.md` for Title Studio and `render/README.md` for the standalone Logo renderer.

## Countdown renderer

The Countdown module is independent of the title renderer. Its default scene starts at 10:00, reaches zero, then holds for five seconds. The New Year / JIHANKI Clock preset adds a 6-second machine intro and a 25-second fireworks outro; the finale uses staggered volleys and a larger overlapping final shell while preserving the clock and date readout.

```bash
python render/countdown_render.py --scene new-year-2027
python render/countdown_render.py --scene new-year-2027 --preset jihanki-terminal
python render/countdown_render.py --scene new-year-2027 --preset split-flap --aspect 9:16 --countdown-seconds 60
python render/countdown_render.py --scene new-year-2027 --preset new-year-jihanki --countdown-seconds 120
python render/countdown_render.py --scene new-year-2027 --target-utc 2026-12-31T21:00:00Z --target-label "01 JAN 2027 / 00:00 MSK"
```

The lead-in defines the fixed clip timeline. A timezone-aware target instant is stored as the intended zero moment and determines the render start. Rendering does not wait for wall-clock time. Formats: automatic, MM:SS, HH:MM:SS and DD:HH:MM:SS. Ratios: 16:9, 4:3 and 9:16. Quick ranges include 30 seconds, 1, 2, 3, 5, 10 and 15 minutes; custom HH:MM:SS durations from 1 second to 24 hours are supported. Enter a custom duration and use **SAVE CUSTOM RANGE** to retain it in the browser for later sessions. Analog presets include Broadcast Clock, Classic Dial and New Year / JIHANKI Clock. The target timestamp is rendered larger in Japanese era format; the progress line advances with a glowing gain marker.
