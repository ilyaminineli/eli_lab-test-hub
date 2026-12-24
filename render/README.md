# ELI_LAB Logo renderer

The Logo Studio retains its original nine motion directions and adds the later Identity sequence as a tenth option. The selected motion, palette, tempo and displacement are shared by the live preview and WebM export.

## Motion studies

1. **Vector lock** — six independent components converge and snap into registration.
2. **Trace / reveal** — contour drawing hands over to the filled mark.
3. **Phase shift** — delayed chromatic registrations separate and collapse.
4. **Signal drift** — the assembled mark remains in a subtle continuous ambient state.
5. **Orbit trace** — contour registration with calibrated orbital rings.
6. **Comet trace** — moving luminous contour heads.
7. **Raster etch** — a travelling scan boundary exposes the mark.
8. **Fragment pulse** — broken contour segments resolve into continuous geometry.
9. **Cascade trace** — the dot and structural components arrive in a deliberate sequence.
10. **Identity sequence** — the additional component-assembly and exposure study.

All ten directions use the six original vector paths. The source geometry is checked against the combined SVG artwork. The analogue finish is deliberately restrained: fine transport movement, calibration marks, dust points and a thin frame; no enlarged full-frame noise layer.

## WebM delivery

- 1920 × 1080, 30 fps, 8 seconds.
- Silent WebM, VP9 when available and VP8 fallback.
- Browser export encodes each rendered canvas frame with WebCodecs and an explicit microsecond timestamp, then muxes the encoded VP9/VP8 frames into WebM. It does not depend on real-time capture scheduling or background-tab frame rates.
- The WebM container includes a fixed timecode scale, duration, per-frame timestamps and cue points for seeking.
- If WebCodecs is unavailable or encoding fails, the exporter reports an error instead of delivering a mistimed file.
- The command-line renderer uses the same production browser preview and can render one mode or the complete collection.

Install and render:

```bash
python -m pip install -r render/requirements.txt
python -m playwright install chromium
python render/render.py --mode lock
python render/render.py --mode all
```

Choose one of `lock`, `trace`, `phase`, `drift`, `orbit`, `comet`, `raster`, `fragment`, `cascade`, or `identity`. Outputs are written to `renders/eli-lab-logo-<mode>.webm` with a `render-spec.json` manifest.

The six source SVG paths remain unchanged; no redraw, auto-tracing or geometry simplification is performed.
