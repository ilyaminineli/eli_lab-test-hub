# ELI_LAB Logo renderer

The Logo Studio now uses one unified identity sequence. The former nine-mode experiment set is retired from the interface and command-line renderer.

## Identity sequence

- Six original vector components register into the combined mark.
- A restrained exposure pass confirms the registration.
- The mark holds with subtle transport weave and analogue film details.
- Fine grain, gate weave, dust, calibration ticks, perforation windows and a travelling exposure line match the Title and Countdown finish.
- The source SVG geometry is validated against all six component files before rendering.

## WebM delivery

- 1920 × 1080 by default; even dimensions from 640 × 360 are supported.
- 30 fps by default; 1–60 fps supported.
- 8 seconds by default; 3–30 seconds supported.
- Silent WebM, VP9 when available and VP8 fallback.
- Browser export is available directly from the Logo tab.

Install and render:

```bash
python -m pip install -r render/requirements.txt
python -m playwright install chromium
python render/render.py
```

Custom delivery:

```bash
python render/render.py --duration 10 --fps 30 --width 1920 --height 1080
python render/render.py --duration 8 --width 1440 --height 1080 --output renders/4x3
```

The renderer writes `renders/eli-lab-logo-identity.webm` and `renders/render-spec.json`. The WebM is produced directly by Chromium's MediaRecorder; FFmpeg is not required.

No logo redraw, auto-tracing or geometry simplification is performed.
