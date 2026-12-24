#!/usr/bin/env python3
"""Validate title presets, date conversion and generated renderer JavaScript."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from html.parser import HTMLParser

from title_render import (
    BUILTIN_SVG,
    PALETTES,
    TITLE_PRESETS,
    format_reiwa_date,
    page_html,
)


class InlineScripts(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.items: list[str] = []
        self.active = False
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() == "script":
            self.active = True
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.active:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self.active:
            self.items.append("".join(self.parts))
            self.active = False


def check_generated_javascript() -> None:
    scene = {
        "title_ru": "Новогоднее Обращение",
        "title_en": "New Year Address",
        "year": "2027",
        "date": "令和8年12月31日",
        "date_iso": "2026-12-31",
        "duration": 8.0,
        "title_motion": "raster",
        "svg_motion": "raster",
        "svg_scale": 0.62,
        "palette": "amber",
        "palette_values": PALETTES["amber"],
        "title_layout": "terminal",
        "screen_profile": "crt",
        "preset": "jihanki-terminal",
    }
    document = page_html(scene, "", 1920, 1080, 30)
    parser = InlineScripts()
    parser.feed(document)
    renderer_script = next((script for script in parser.items if "function draw(sec)" in script), None)
    assert renderer_script, "Generated render page must contain its frame renderer."
    if shutil.which("node"):
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as handle:
            handle.write(renderer_script)
            script_path = handle.name
        try:
            result = subprocess.run(["node", "--check", script_path], capture_output=True, text=True)
            if result.returncode:
                raise AssertionError(result.stderr or "Generated renderer JavaScript is invalid.")
        finally:
            from pathlib import Path
            Path(script_path).unlink(missing_ok=True)


def main() -> None:
    assert BUILTIN_SVG.is_file(), "Default ELI_LAB SVG asset is missing."
    assert format_reiwa_date("2026-12-31") == "令和8年12月31日"
    assert format_reiwa_date("2019-05-01") == "令和元年5月1日"
    assert set(TITLE_PRESETS) == {
        "broadcast-slate", "jihanki-terminal", "archive-plate", "identity-signal", "new-year-jihanki"
    }
    for name, preset in TITLE_PRESETS.items():
        assert preset["layout"] in {"center", "terminal", "archive"}, name
        assert preset["screen_profile"] in {"clean", "crt"}, name
        assert preset["palette"] in PALETTES, name
        assert preset["svg_source"] == "eli_lab", name
        assert 0.1 <= preset["svg_scale"] <= 1.5, name
    assert PALETTES["nonbinary"]["accent"] == "#FCF434"
    assert PALETTES["nonbinary"]["paper"] == "#FFFFFF"
    assert PALETTES["nonbinary"]["secondary"] == "#B98AE0"
    assert "flag_colors" not in PALETTES["nonbinary"]
    nonbinary_scene = {
        "title_ru": "Тест палитры", "title_en": "Palette Test", "year": "2027",
        "date": "令和8年12月31日", "date_iso": "2026-12-31", "duration": 8.0,
        "title_motion": "signal", "svg_motion": "lock", "svg_scale": .7,
        "palette": "nonbinary", "palette_values": PALETTES["nonbinary"],
        "title_layout": "center", "screen_profile": "clean", "preset": "identity-signal",
    }
    nonbinary_document = page_html(nonbinary_scene, "", 1920, 1080, 30)
    assert "drawPaletteMark" not in nonbinary_document
    try:
        format_reiwa_date("2019-04-30")
    except ValueError:
        pass
    else:
        raise AssertionError("Pre-Reiwa dates must not pass the calendar-date contract.")
    check_generated_javascript()
    print("title presets, built-in SVG, Reiwa date and render-page JavaScript: OK")


if __name__ == "__main__":
    main()
