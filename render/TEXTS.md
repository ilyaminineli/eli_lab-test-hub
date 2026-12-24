# eli_lab Text Studio

The Texts desk creates typographic inserts as independent visual masters. It is designed to sit over the text-free backgrounds from **04 / SCENES**, while also supporting its own dark archive, matte-paper and oxide grounds.

## Tracks

- **Kicker** — small contextual line, such as an archive label or section marker.
- **Primary** — the main statement; supports manual line breaks and automatic wrapping.
- **Secondary** — supporting line or translation.

Each track has its own entrance offset. The primary track supports six reveal behaviours:

- **Registration snap** — cyan/oxide ghost registrations converge into the paper-white text.
- **Raster exposure** — the line is revealed by a horizontal scan boundary.
- **Typewriter** — characters are exposed sequentially with a temporary cursor.
- **Mechanical lines** — lines appear in stepped, gated passes.
- **Paper slide** — a restrained vertical movement resolves into position.
- **Soft dissolve** — a controlled exposure fade.

## Composition and material

Five layouts are available: Archive Plate, Center Register, Terminal Slate, Lower Third and Caption Strip. Alignment, primary scale, vertical position, ink palette, grain amount and frame treatment are independently adjustable.

The scene background follows the selection in the Texts desk's **Scene Plate** selector, which is synchronized with **04 / SCENES**. Alternatively choose a clean dark archive, matte-paper or oxide ground.

The primary track wraps automatically, including Japanese/CJK text, and keeps native glyph shaping where the browser supports canvas letter spacing. The analogue finish uses a subtle film-grain tile, gate weave, moving dust, vertical scratches, light leak and registration marks. The texture is deliberately restrained around the type so the message remains readable.

## Speech comparison

The **Speech Line / Five Compositions** controls load the same three tracks into each layout so composition can be judged without changing the words:

- Kicker: `NEW YEAR / 2027`
- Primary: `Happy New Year, my friends.`
- Secondary: `あけましておめでとうございます`

Choose Archive, Center, Terminal, Lower Third or Caption. The text remains editable after loading the sample; the comparison controls only set the composition and restore these sample lines.

## Export

The browser renders silent WebM clips at 1920 × 1080 / 30 fps. Clip duration is adjustable from 2 to 120 seconds. The selected scene plate remains live behind the typography during capture.

The export is a finished insert, not an audio mix. Add speech, music or other sound in the edit. For a delivery requiring MP4, transcode the WebM after export:

```bash
ffmpeg -i insert.webm -c:v libx264 -pix_fmt yuv420p -crf 18 -an insert.mp4
```
