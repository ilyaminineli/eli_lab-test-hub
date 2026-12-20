# ELI_LAB motion renderer

Deterministic export tooling for the four motion directions in Motion Study 002.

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
python render/render.py --mode all
```

The script writes these files into `renders/`:

- `01-vector-lock.mp4`
- `02-trace-reveal.mp4`
- `03-phase-shift.mp4`
- `04-signal-drift.mp4`
- `render-spec.json`

Render one mode or override the preset:

```bash
python render/render.py --mode phase --duration 8 --output renders/phase-8s
python render/render.py --mode all --width 3840 --height 2160 --fps 30 --output renders/4k
```

The renderer creates controlled motion frames in a browser canvas, records the stream, then encodes H.264 with FFmpeg. The final output is padded to the exact requested frame count so every clip has a clean, consistent duration. A GitHub Actions smoke test renders all four modes at a reduced frame size and verifies their encoded delivery properties on every relevant change.

## Motion directions

- **Vector lock:** staggered opposing component vectors, controlled overshoot, registered hold.
- **Trace / reveal:** SVG contour draw, then a fill handoff.
- **Phase shift:** displaced cyan and oxide registrations converge into the clean mark.
- **Signal drift:** low-amplitude seamless loop with matching start/end phase.

No logo redraw, auto-tracing or geometry simplification is performed.
