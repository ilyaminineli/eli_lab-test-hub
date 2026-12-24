#!/usr/bin/env python3
"""Static checks for the Title Studio homepage and its inline preview script."""
from __future__ import annotations
import shutil
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
REQUIRED_IDS = (
    "titleCanvas", "titleWebmExport", "titleWebmStatus", "titleSvgFile", "titleSvgSource", "titleSvgMotion",
    "titleAspect", "titlePalette", "titleEyebrow", "titleExportCommand", "titlePreset", "countdownCanvas", "countdownTarget", "countdownLeadIn", "countdownPreset",
    "textCanvas", "textKicker", "textPrimary", "textSecondary", "textMotion", "textStyle", "textExport", "personalCanvas", "personalExport"
)

class ScriptParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.inside = False
        self.current = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script" and not any(k == "src" for k, _ in attrs):
            self.inside = True
            self.current = []

    def handle_data(self, data):
        if self.inside:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "script" and self.inside:
            self.scripts.append("".join(self.current))
            self.inside = False
            self.current = []

def main():
    source = INDEX.read_text(encoding="utf-8")
    missing = [item for item in REQUIRED_IDS if f'id="{item}"' not in source]
    if missing:
        raise SystemExit("Missing Title Studio controls: " + ", ".join(missing))
    if "value=\"2026-12-31\"" not in source or "type=\"date\"" not in source:
        raise SystemExit("Title date must use a calendar date input.")
    if "令和8年12月31日" not in source or "formatReiwaDate" not in source:
        raise SystemExit("The selected date must be rendered as Japanese Reiwa notation.")
    if '<option value="eli_lab" selected>ELI_LAB LOGO</option>' not in source:
        raise SystemExit("The ELI_LAB SVG must be selected by default.")
    if "data-tool-panel=\"countdown\"" not in source or "countdown_render.py" not in source:
        raise SystemExit("Countdown renderer section is missing.")
    if "data-tool-panel=\"texts\"" not in source or "data-tool-tab=\"texts\"" not in source:
        raise SystemExit("Independent Texts desk is missing.")
    if "new-year-jihanki" not in source or "filmPattern" not in source:
        raise SystemExit("Analogue title finish or New Year JIHANKI preset is missing.")
    if "EVENT TITLE SYSTEM" in source:
        raise SystemExit("Decorative micro-label returned to Title Studio.")

    parser = ScriptParser()
    parser.feed(source)
    preview = next((s for s in parser.scripts if "getElementById('titleCanvas')" in s or 'getElementById("titleCanvas")' in s), None)
    if not preview:
        raise SystemExit("Could not locate the Title Studio preview script.")

    node = shutil.which("node")
    if node:
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as handle:
            handle.write(preview)
            script_path = Path(handle.name)
        result = subprocess.run([node, "--check", str(script_path)], capture_output=True, text=True)
        script_path.unlink(missing_ok=True)
        if result.returncode:
            raise SystemExit(result.stderr or "Title Studio JavaScript syntax check failed.")
    print("Title Studio controls and preview script: OK")

if __name__ == "__main__":
    main()
