# ELI_LAB — Motion identity study

A vector-first motion playground and production renderer built around the supplied ELI_LAB mark.

## Preview

Once GitHub Pages is enabled for this repository, the interactive preview is published at:

**https://ilyaminineli.github.io/eli_lab-test-hub/**

The preview provides nine motion directions: Vector Lock, Trace / Reveal, Phase Shift, Signal Drift, Orbit Trace, Comet Trace, Raster Etch, Fragment Pulse and Cascade Trace. The five new presets extend the trace-led drawing style with orbital registration, moving light heads, scan engraving, segmented pulses and sequential component assembly. The controls let you compare behaviour and adjust tempo, displacement and mark colour.

## Production render

The repository includes a deterministic video renderer in `render/`. Use `--mode new` for the five new trace variations, or `--mode all` for all nine presets.

Master delivery preset: **1920×1080 · 30 fps · 6 seconds · 180 frames · H.264 MP4 · no audio**.

Install the renderer and export all four directions:

```bash
python -m pip install -r render/requirements.txt
python -m playwright install chromium
python render/render.py --mode all
```

See [render/README.md](render/README.md) for individual modes and 4K / alternate-duration presets.

## Original assets

- `assets/logo/source/eli_lab-logo.svg` — supplied combined logo.
- `assets/logo/parts/0.svg` through `5.svg` — six supplied component exports.
- The renderer checks every component path against the combined source logo before it renders.
- The preview embeds the same vector paths for crisp responsive display.
