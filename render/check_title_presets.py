#!/usr/bin/env python3
"""Validate the title preset registry, default SVG and Reiwa date formatter."""
from __future__ import annotations

from title_render import BUILTIN_SVG, PALETTES, TITLE_PRESETS, format_reiwa_date


def main() -> None:
    assert BUILTIN_SVG.is_file(), "Default ELI_LAB SVG asset is missing."
    assert format_reiwa_date("2026-12-31") == "令和8年12月31日"
    assert format_reiwa_date("2019-05-01") == "令和1年5月1日"
    assert set(TITLE_PRESETS) == {
        "broadcast-slate", "jihanki-terminal", "archive-plate", "identity-signal"
    }
    for name, preset in TITLE_PRESETS.items():
        assert preset["layout"] in {"center", "terminal", "archive"}, name
        assert preset["screen_profile"] in {"clean", "crt"}, name
        assert preset["palette"] in PALETTES, name
        assert preset["svg_source"] == "eli_lab", name
        assert 0.1 <= preset["svg_scale"] <= 1.5, name
    assert "nonbinary" in PALETTES
    try:
        format_reiwa_date("2019-04-30")
    except ValueError:
        pass
    else:
        raise AssertionError("Pre-Reiwa dates must not pass the calendar-date contract.")
    print("title presets, built-in SVG and Reiwa date conversion: OK")


if __name__ == "__main__":
    main()
