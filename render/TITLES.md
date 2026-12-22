# ELI_LAB Title Renderer

A reusable, frame-controlled title compositor for event graphics. The first scene is
**Новогоднее Обращение / New Year Address — 2027**.

## Render master

```bash
python -m pip install -r render/requirements.txt
python -m playwright install chromium
python render/title_render.py --scene new-year-address-2027
```

Output: `renders/titles/new-year-address-2027.mp4` and a JSON sidecar.
Default master: 1920×1080, 30 fps, 8 seconds, H.264 MP4, no audio.

## Preview still

```bash
python render/title_render.py --scene new-year-address-2027 --preview-only
```

## Custom delivery

```bash
python render/title_render.py --scene new-year-address-2027 --width 3840 --height 2160 --fps 30 --duration 8
```

Scene data lives in `render/title_scenes.json`. Renderer output is frame deterministic:
time is derived from elapsed capture time and normalized into a scene timeline. The
preview still is useful for checking layout before an expensive master render.

## Design direction

Dark instrument-like field, restrained grid and registration marks, warm off-white
Russian title, quieter English translation, signal-lime rule and year lockup. Text is
drawn by the browser renderer at output resolution; it is not baked into a generated
background image. This keeps language, spelling and layout crisp and editable.
