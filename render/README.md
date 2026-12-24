# ELI_LAB motion renderer

Deterministic export tooling for the nine motion directions in Motion Study 003.

## Master delivery preset

- 1920 × 1080
- 30 fps
- 6 seconds / 180 frames per clip
- MP4 / H.264 / yuv420p
- No audio; opaque near-black background
- All six source SVG paths are validated against the supplied combined logo before rendering

## Requirements

- Python 3.10+
- FFmpeg on PATH
- Chromium (Playwright-managed or a system Chromium installation)

Install and render:

```bash
python -m pip install -r render/requirements.txt
python -m playwright install chromium
python render/render.py --mode new
# or regenerate the original four and all five new directions
python render/render.py --mode all
```

The script writes these files into `renders/`:

- `01-vector-lock.mp4`
- `02-trace-reveal.mp4`
- `03-phase-shift.mp4`
- `04-signal-drift.mp4`
- `05-orbit-trace.mp4`
- `06-comet-trace.mp4`
- `07-raster-etch.mp4`
- `08-fragment-pulse.mp4`
- `09-cascade-trace.mp4`
- `render-spec.json`

Render one mode or override the preset:

```bash
python render/render.py --mode phase --duration 8 --output renders/phase-8s
python render/render.py --mode all --width 3840 --height 2160 --fps 30 --output renders/4k
```

The renderer creates controlled motion frames in a browser canvas, records the stream, then encodes H.264 with FFmpeg. All nine directions now share a restrained analogue finish: deterministic fine grain, gate weave, dust, vertical scratches, frame-edge calibration ticks, perforation windows and a travelling exposure line. The logo geometry receives only a sub-pixel transport weave; the source paths are never altered. The final output is padded to the exact requested frame count so every clip has a clean, consistent duration. Use `--mode new` to render only the five trace-led variations or `--mode all` for the complete nine-preset set. A GitHub Actions smoke test renders every preset at a reduced frame size and verifies its encoded delivery properties.

## Motion directions

- **Vector lock:** staggered opposing component vectors, controlled overshoot, registered hold.
- **Trace / reveal:** SVG contour draw, then a fill handoff.
- **Phase shift:** displaced cyan and oxide registrations converge into the clean mark.
- **Signal drift:** low-amplitude seamless loop with matching start/end phase.
- **Orbit trace:** the contours register in staggered order while calibration arcs rotate around the mark.
- **Comet trace:** luminous heads travel along each path, leaving a soft directional tail.
- **Raster etch:** the filled mark is exposed top-to-bottom by a scanning engraving boundary.
- **Fragment pulse:** broken contour segments contract their gaps and resolve into continuous paths.
- **Cascade trace:** the small dot, letters and structural strokes draw in a deliberate sequence.

No logo redraw, auto-tracing or geometry simplification is performed.
