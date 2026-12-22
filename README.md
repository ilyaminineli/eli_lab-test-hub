# ELI_LAB — Motion & Title Studio

The homepage now contains two connected work areas:

- **Title Studio** — interactive editable preview for event title cards.
- **Logo Motion Study** — the original nine ELI_LAB mark animation directions.

## Title renderer

The first title scene is **Новогоднее Обращение / New Year Address — 2027**.

### Install

From the repository root:

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
```

The Python requirements install Playwright and `imageio-ffmpeg`. The latter provides an FFmpeg executable if a system FFmpeg is not already available.

### Render the title master

```bash
python render/title_render.py --scene new-year-address-2027
```

Default output: `renders/titles/new-year-address-2027.mp4` plus a JSON metadata sidecar.

Master format: **1920×1080 · 30 fps · 8 seconds · H.264 MP4 · no audio**.

### Preview still

```bash
python render/title_render.py --scene new-year-address-2027 --preview-only
```

### Custom delivery

```bash
python render/title_render.py --scene new-year-address-2027 --width 3840 --height 2160 --fps 30 --duration 8
```

Scene configuration: `render/title_scenes.json`. See [render/TITLES.md](render/TITLES.md) for full instructions.

## Existing logo-motion renderer

```bash
python render/render.py --mode new
# or
python render/render.py --mode all
```

Both render pipelines share the root requirements file. FFmpeg is resolved from the system PATH first, then from the `imageio-ffmpeg` package.
