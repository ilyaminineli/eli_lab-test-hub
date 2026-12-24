#!/usr/bin/env python3
"""Render one or all ELI_LAB Logo motion studies through the production browser preview."""
from __future__ import annotations

import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
MODES = ("lock", "trace", "phase", "drift", "orbit", "comet", "raster", "fragment", "cascade", "identity")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("all", *MODES), default="all",
                        help="Motion study to render; 'all' renders the complete collection.")
    parser.add_argument("--output", type=Path, default=ROOT / "renders")
    args = parser.parse_args()

    args.output.mkdir(parents=True, exist_ok=True)
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    rendered: list[dict[str, object]] = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                args=["--no-sandbox", "--disable-dev-shm-usage"]
            )
            page = browser.new_page(
                viewport={"width": 1440, "height": 1000},
                device_scale_factor=1,
                accept_downloads=True,
            )
            page.goto(f"http://127.0.0.1:{server.server_port}/index.html",
                      wait_until="domcontentloaded")
            page.locator('[data-tool-tab="logo"]').click()
            page.locator("#logoCanvas").wait_for(state="visible")
            modes = MODES if args.mode == "all" else (args.mode,)

            for mode in modes:
                page.locator(f'.mode-btn[data-mode="{mode}"]').click()
                page.wait_for_timeout(120)
                status = page.locator("#logoWebmStatus")
                downloads = []
                page.on("download", lambda item, bucket=downloads: bucket.append(item))
                page.locator("#logoWebmExport").click()
                page.wait_for_function(
                    "() => { const s=document.querySelector('#logoWebmStatus').textContent; "
                    "return s.startsWith('READY') || s.startsWith('EXPORT FAILED') "
                    "|| s.startsWith('FRAME DEADLINE') || s.startsWith('TAB HIDDEN') "
                    "|| s.startsWith('FRAME-CONTROLLED') || s.startsWith('WEBM NOT') "
                    "|| s.startsWith('NO WEBM') || s.startsWith('KEEP THE LOGO') "
                    "|| s.startsWith('WEB CODECS'); }",
                    timeout=45000,
                )
                state = status.inner_text()
                if not state.startswith("READY"):
                    raise RuntimeError(f"{mode} WebM export failed: {state}")
                if len(downloads) != 1:
                    raise RuntimeError(f"{mode} WebM export reported READY without one download.")
                target = args.output / f"eli-lab-logo-{mode}.webm"
                downloads[0].save_as(target)
                if not target.exists() or not target.stat().st_size:
                    raise RuntimeError(f"{mode} WebM output is empty.")
                rendered.append({
                    "mode": mode,
                    "render": target.name,
                    "bytes": target.stat().st_size,
                    "width": 1920,
                    "height": 1080,
                    "fps": 30,
                    "duration_seconds": 8,
                    "frame_count": 240,
                    "audio": "none",
                    "format": "WebM / VP9 or VP8",
                })
                print(f"Rendered {target} ({target.stat().st_size / 1048576:.2f} MiB)")
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    spec = {
        "project": "ELI_LAB Logo Motion Studies",
        "source": "Production Logo Studio canvas renderer; six original vector paths",
        "master": {"width": 1920, "height": 1080, "fps": 30, "duration_seconds": 8},
        "renders": rendered,
        "audio": "none",
    }
    (args.output / "render-spec.json").write_text(
        json.dumps(spec, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
