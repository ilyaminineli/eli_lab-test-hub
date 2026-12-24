#!/usr/bin/env python3
"""Serve the project locally and smoke-test the Logo and Title Studio sections."""
from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]



def main() -> None:
    errors: list[str] = []
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}/index.html", wait_until="domcontentloaded")

            page.wait_for_function(
                "document.querySelector('#titleSvgStatus').textContent === 'ELI_LAB LOGO'",
                timeout=10000,
            )
            assert page.locator("#panel-titles").is_visible()
            assert page.locator("#panel-logo").is_hidden()
            assert page.locator("#titleEyebrow").input_value() == "2026-12-31"
            assert page.locator("#titleDatePreview").inner_text() == "令和8年12月31日"

            page.locator("#titleEyebrow").fill("2026-12-30")
            assert page.locator("#titleDatePreview").inner_text() == "令和8年12月30日"
            page.locator("#titlePalette").select_option("nonbinary")
            title_nonbinary_hash = page.locator("#titleCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(c.width*.25,c.height*.25,c.width*.5,c.height*.5).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            assert title_nonbinary_hash != 0, "Nonbinary palette preview must render."
            page.locator("#titlePreset").select_option("jihanki-terminal")
            assert page.locator("#titlePalette").input_value() == "amber"
            assert "--preset jihanki-terminal" in page.locator("#titleExportCommand").inner_text()
            page.locator("#titlePreset").select_option("identity-signal")
            assert page.locator("#titlePalette").input_value() == "nonbinary"
            assert page.locator("#titleExportCommand").inner_text().find("--date-iso") >= 0

            page.locator('[data-tool-tab="countdown"]').click()
            assert page.locator("#panel-countdown").is_visible()
            page.wait_for_function("document.querySelector('#countdownState').textContent.startsWith('READY')", timeout=10000)
            assert page.locator("#countdownReadout").inner_text() == "00:30"
            page.locator("#countdownPreset").select_option("jihanki-terminal")
            assert page.locator("#countdownPalette").input_value() == "amber"
            assert "--preset jihanki-terminal" in page.locator("#countdownExportCommand").inner_text()
            page.locator("#countdownPreset").select_option("signal-digital")
            page.locator("#countdownPalette").select_option("signal")
            digital_hash = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(c.width*.25,c.height*.28,c.width*.5,c.height*.5).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            page.locator("#countdownPreset").select_option("split-flap")
            assert page.locator("#countdownPalette").input_value() == "paper"
            page.locator("#countdownPalette").select_option("signal")
            flap_hash = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(c.width*.25,c.height*.28,c.width*.5,c.height*.5).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            assert flap_hash != digital_hash, "Split-flap should render a distinct canvas layout."
            page.locator("#countdownPalette").select_option("nonbinary")
            nonbinary_hash = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(c.width*.25,c.height*.28,c.width*.5,c.height*.5).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            assert nonbinary_hash != digital_hash, "Nonbinary palette should alter the countdown composition."
            page.locator("#countdownPreset").select_option("analog-broadcast")
            analog_hash = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(c.width*.25,c.height*.28,c.width*.5,c.height*.5).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            assert analog_hash != digital_hash, "Analog clock should be visually distinct from digital."
            page.locator("#countdownPreset").select_option("new-year-jihanki-clock")
            assert page.locator("#countdownPalette").input_value() == "amber"
            assert page.locator("#countdownIntro").input_value() == "6", "JIHANKI clock should default to a six-second intro."
            assert page.locator("#countdownOutro").input_value() == "25", "JIHANKI clock should default to a 25-second outro."
            assert "--intro-seconds 6" in page.locator("#countdownExportCommand").inner_text()
            assert "--outro-seconds 25" in page.locator("#countdownExportCommand").inner_text()
            intro_before = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            page.locator("#countdownPlay").click()
            page.wait_for_timeout(300)
            intro_after = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            assert intro_after != intro_before, "JIHANKI opening calibration should animate in the browser preview."
            page.locator("#countdownPlay").click()
            page.locator("#countdownRestart").click()
            date_hash_before = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(c.width*.12,c.height*.80,c.width*.76,c.height*.05).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            page.locator("#countdownTarget").evaluate("(el) => { el.value='2027-01-02T00:00:00'; el.dispatchEvent(new Event('input',{bubbles:true})); }")
            date_hash_next = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(c.width*.12,c.height*.80,c.width*.76,c.height*.05).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            assert date_hash_before != date_hash_next, "Japanese era date line must update with the target date."
            page.locator("#countdownTarget").evaluate("(el) => { el.value='2027-01-01T00:00:00'; el.dispatchEvent(new Event('input',{bubbles:true})); }")
            assert page.locator("#countdownStart").input_value().startswith("2026-12-31T23:59:30"), "Debug start must be 31 Dec 2026 23:59:30."
            page.locator("#countdownIntro").fill("0")
            page.locator("#countdownOutro").fill("0")
            page.locator("#countdownLeadIn").fill("00:00:01")
            page.locator("#countdownLeadIn").dispatch_event("change")
            date_before_midnight = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(c.width*.12,c.height*.80,c.width*.76,c.height*.05).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            page.locator("#countdownPlay").click()
            page.wait_for_timeout(1250)
            date_after_midnight = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(c.width*.12,c.height*.80,c.width*.76,c.height*.05).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            assert date_after_midnight != date_before_midnight, "Japanese era date line must roll from 31 Dec to 1 Jan when the countdown ends."
            page.locator("#countdownPlay").click()
            page.locator("#countdownRestart").click()
            page.locator("#countdownLeadIn").fill("00:00:30")
            page.locator("#countdownLeadIn").dispatch_event("change")
            assert page.locator("#countdownTarget").input_value().startswith("2027-01-01T00:00"), "Debug target must be 1 Jan 2027 00:00:00."
            assert page.locator("#countdownLeadIn").input_value() == "00:00:30", "Debug duration must be exactly 30 seconds."
            assert page.locator("#countdownReadout").inner_text() == "00:30", "Digital readout must use the same 30-second interval."
            assert "--countdown-seconds 30" in page.locator("#countdownExportCommand").inner_text(), "Export duration must match the date pair."
            expected_target_utc = page.locator("#countdownTarget").evaluate("(el) => new Date(el.value).toISOString().replace('.000Z','Z')")
            assert expected_target_utc in page.locator("#countdownExportCommand").inner_text(), "Export target must match the local target instant."
            page.locator("#countdownLeadIn").fill("00:00:01")
            page.locator("#countdownLeadIn").dispatch_event("change")
            page.locator("#countdownHold").fill("1")
            with page.expect_download(timeout=20000) as countdown_download_info:
                page.locator("#countdownWebmExport").click()
            countdown_download = countdown_download_info.value
            assert countdown_download.suggested_filename.endswith(".webm"), "Countdown should export a browser WebM."
            assert page.locator("#countdownWebmStatus").inner_text().startswith("READY"), "Countdown WebM render should finish cleanly."
            page.locator("#countdownLeadIn").fill("00:00:30")
            page.locator("#countdownLeadIn").dispatch_event("change")
            # The target is the fixed anchor. Duration changes move only the start.
            page.locator("#countdownLeadIn").fill("00:01:00")
            page.locator("#countdownLeadIn").dispatch_event("change")
            assert page.locator("#countdownTarget").input_value().startswith("2027-01-01T00:00"), "One-minute range must preserve the target."
            assert page.locator("#countdownStart").input_value().startswith("2026-12-31T23:59"), "One-minute range must start at 23:59."
            page.locator("#countdownLeadIn").fill("00:02:00")
            page.locator("#countdownLeadIn").dispatch_event("change")
            assert page.locator("#countdownTarget").input_value().startswith("2027-01-01T00:00"), "Two-minute range must preserve the target."
            assert page.locator("#countdownStart").input_value().startswith("2026-12-31T23:58"), "Two-minute range must start at 23:58."
            page.locator("#countdownLeadIn").fill("00:00:30")
            page.locator("#countdownLeadIn").dispatch_event("change")
            assert page.locator("#countdownTarget").input_value().startswith("2027-01-01T00:00"), "Thirty-second range must preserve the target."
            assert page.locator("#countdownStart").input_value().startswith("2026-12-31T23:59:30"), "Thirty-second range must start at 23:59:30."
            assert page.locator("#countdownReadout").inner_text() == "00:30", "Countdown readout remains 30 seconds."
            assert "--countdown-seconds 30" in page.locator("#countdownExportCommand").inner_text(), "Export duration must follow the edited range."
            page.locator("#countdownTarget").evaluate("(el) => { el.value='2027-01-01T00:01:00'; el.dispatchEvent(new Event('input',{bubbles:true})); }")
            assert page.locator("#countdownStart").input_value().startswith("2027-01-01T00:00:30"), "Editing target must recompute start while preserving duration."
            page.locator("#countdownStart").evaluate("(el) => { el.value='2026-12-31T23:59:30'; el.dispatchEvent(new Event('input',{bubbles:true})); }")
            assert page.locator("#countdownTarget").input_value().startswith("2027-01-01T00:01"), "Editing start must update duration while keeping target fixed."
            assert page.locator("#countdownLeadIn").input_value() == "00:01:30", "Start edit must recalculate duration against the fixed target."
            page.locator("#countdownPreset").select_option("analog-broadcast")
            before_clock = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(c.width*.32,c.height*.30,c.width*.36,c.height*.36).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            page.locator("#countdownPlay").click()
            page.wait_for_timeout(1100)
            after_clock = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(c.width*.32,c.height*.30,c.width*.36,c.height*.36).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            assert after_clock != before_clock, "Analog hands must animate continuously during preview."
            page.locator("#countdownPlay").click()
            page.locator("#countdownRestart").click()
            page.locator("#countdownTarget").fill("2027-01-01T00:00:00")
            page.locator("#countdownLeadIn").fill("00:00:01")
            assert page.locator("#countdownStart").input_value().startswith("2026-12-31T23:59:59"), "One-second countdown must begin one second before the fixed target."
            finale_before = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(0,c.height*.82,c.width,c.height*.18).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            page.locator("#countdownPlay").click()
            page.wait_for_timeout(1250)
            finale_hash = page.locator("#countdownCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(0,c.height*.82,c.width,c.height*.18).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            assert finale_hash != finale_before, "The countdown finale should animate its end-state overlay."
            page.locator("#countdownPlay").click()
            page.locator("#countdownRestart").click()
            page.locator("#countdownLeadIn").fill("00:01:30")
            page.locator("#countdownSaveRange").click()
            assert page.locator('[data-saved-range="90"]').count() == 1
            page.locator('[data-saved-range="90"]').click()
            assert page.locator("#countdownLeadIn").input_value() == "00:01:30"
            page.locator("#countdownLeadIn").fill("00:00:10")
            assert "--countdown-seconds 10" in page.locator("#countdownExportCommand").inner_text()
            assert "--target-utc" in page.locator("#countdownExportCommand").inner_text()
            page.locator('[data-tool-tab="scenes"]').click()
            assert page.locator("#panel-scenes").is_visible()
            assert page.locator("#panel-countdown").is_hidden(), "Scenes must be independent of Countdown."
            scene_select = page.locator("#personalRecipient")
            assert scene_select.locator("option").count() == 36, "Expected 36 speech, place, personal, intercut and art-insert scenes."
            assert scene_select.locator("optgroup").count() == 5, "Scenes should be grouped by speech, places, personal greetings, intercuts and art inserts."
            assert page.locator("#personalStatus").inner_text() == "SCENE 01 / 36"
            scene_canvas = page.locator("#personalCanvas")
            def scene_hash() -> int:
                return scene_canvas.evaluate("(c) => { const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            opening_hash = scene_hash()
            page.wait_for_timeout(250)
            moving_hash = scene_hash()
            assert moving_hash != opening_hash, "Scene backgrounds should animate continuously."
            scene_select.select_option("10")
            assert page.locator("#personalStatus").inner_text() == "SCENE 11 / 36"
            page.wait_for_timeout(1000)
            boiler_hash = scene_hash()
            assert boiler_hash != opening_hash, "Recipient scene selection should render a distinct background."
            scene_select.select_option("35")
            assert page.locator("#personalStatus").inner_text() == "SCENE 36 / 36"
            for scene_index in range(26, 36):
                scene_select.select_option(str(scene_index))
                page.wait_for_timeout(40)
            assert page.locator("#personalStatus").inner_text() == "SCENE 36 / 36"
            scene_select.select_option("18")
            assert page.locator("#personalStatus").inner_text() == "SCENE 19 / 36"
            assert page.locator("#personalDuration").input_value() == "24"
            assert page.locator("#personalExportStatus").inner_text() == "SEAMLESS LOOP / 24 SEC"
            page.locator("#personalDuration").fill("2")
            page.locator("#personalDuration").dispatch_event("change")
            assert page.locator("#personalExportStatus").inner_text() == "SEAMLESS LOOP / 2 SEC"
            with page.expect_download(timeout=15000) as download_info:
                page.locator("#personalExport").click()
            scene_download = download_info.value
            assert scene_download.suggested_filename.endswith(".webm"), "Scene render should download as a WebM video."
            page_source = (ROOT / "index.html").read_text(encoding="utf-8")
            scene_scripts = re.findall(r"<script\b[^>]*>([\s\S]*?)</script>", page_source)
            scene_script = next((script for script in scene_scripts if 'getElementById("personalCanvas")' in script), "")
            assert scene_script, "Could not locate the Scenes renderer script."
            assert "fillText" not in scene_script and "strokeText" not in scene_script, "Scene canvas must remain free of greeting copy."
            for scene_kind in ("kiln", "gallery", "edit", "bus", "rooftop", "printroom", "table", "winterroad", "deck", "trainwindow"):
                assert f'case "{scene_kind}"' in scene_script, f"Missing renderer for scene kind: {scene_kind}."

            page.locator('[data-tool-tab="texts"]').click()
            assert page.locator("#panel-texts").is_visible()
            assert page.locator("#panel-scenes").is_hidden(), "Texts must be an independent desk."
            assert page.locator("#textSceneMirror option").count() == 36
            assert page.locator("[data-text-sample-style]").count() == 5, "Texts should expose all five comparison compositions."
            page.locator("#textCompareReset").click()
            assert page.locator("#textKicker").input_value() == "NEW YEAR / 2027"
            assert page.locator("#textPrimary").input_value() == "Happy New Year, my friends."
            assert page.locator("#textSecondary").input_value() == "あけましておめでとうございます"
            for sample_style in ("archive", "center", "terminal", "lower", "caption"):
                page.locator(f'[data-text-sample-style="{sample_style}"]').click()
                assert page.locator("#textStyle").input_value() == sample_style
                assert page.locator("#textPrimary").input_value() == "Happy New Year, my friends."
            assert page.locator("#textSceneMirror optgroup").count() == 5
            page.locator("#textPrimary").fill("A different kind of signal")
            page.locator("#textMotion").select_option("type")
            page.locator("#textStyle").select_option("archive")
            page.locator("#textBackdrop").select_option("paper")
            for text_motion in ("register", "raster", "type", "mechanical", "slide", "dissolve"):
                page.locator("#textMotion").select_option(text_motion)
                page.wait_for_timeout(45)
                assert page.locator("#textCanvas").evaluate("(c) => c.width === 1920 && c.height === 1080"), "Text motion must retain the 1080p master canvas."
            for text_layout in ("archive", "center", "terminal", "lower", "caption"):
                page.locator("#textStyle").select_option(text_layout)
                page.wait_for_timeout(45)
                assert page.locator("#textCanvas").evaluate("(c) => c.width === 1920"), "Text composition must remain renderable."
            page.locator("#textSceneMirror").select_option("25")
            assert page.locator("#personalRecipient").input_value() == "25", "Text desk scene selection must stay synchronized with Scenes."
            page.locator("#textPrimary").fill("冬の夜に\nまだ見ぬ景色へ")
            page.wait_for_timeout(100)
            assert page.locator("#textCanvas").evaluate("(c) => c.width === 1920"), "Japanese multiline text must remain renderable."
            page.locator("#textBackdrop").select_option("paper")
            text_canvas = page.locator("#textCanvas")
            text_hash_before = text_canvas.evaluate("(c) => { const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            page.wait_for_timeout(250)
            text_hash_after = text_canvas.evaluate("(c) => { const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            assert text_hash_after != text_hash_before, "Text insert preview and analogue finish should animate."
            page.locator("#textDuration").fill("2")
            assert not errors, "Browser JavaScript errors before text render: " + " | ".join(errors)
            text_downloads = []
            page.on("download", lambda download: text_downloads.append(download))
            page.locator("#textExport").click()
            page.wait_for_function("(() => { const s=document.querySelector('#textExportStatus').textContent; return s.startsWith('RENDER READY') || s.startsWith('RENDER FAILED') || s.startsWith('WEBM NOT') || s.startsWith('NO WEBM'); })()", timeout=20000)
            text_render_status = page.locator("#textExportStatus").inner_text()
            assert text_render_status.startswith("RENDER READY"), "Text WebM render failed: " + text_render_status
            assert len(text_downloads) == 1 and text_downloads[0].suggested_filename.endswith(".webm"), "Text insert WebM download did not complete."
            page.locator('[data-tool-tab="titles"]').click()
            page.locator("#titlePreset").select_option("new-year-jihanki")
            assert page.locator("#titlePalette").input_value() == "amber"
            assert "--preset new-year-jihanki" in page.locator("#titleExportCommand").inner_text()
            title_before = page.locator("#titleCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            page.wait_for_timeout(250)
            title_after = page.locator("#titleCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
            assert title_after != title_before, "Title analogue finishing should animate."
            title_downloads = []
            page.on("download", lambda download: title_downloads.append(download))
            page.locator("#titleWebmExport").click()
            try:
                page.wait_for_function("(() => { const s=document.querySelector('#titleWebmStatus').textContent; return s.startsWith('READY') || s.startsWith('RENDER FAILED') || s.startsWith('NO WEBM') || s.startsWith('WEBM NOT'); })()", timeout=60000)
            except Exception as exc:
                raise AssertionError("Title WebM render stalled at: " + page.locator("#titleWebmStatus").inner_text()) from exc
            title_render_status = page.locator("#titleWebmStatus").inner_text()
            assert title_render_status.startswith("READY"), "Title WebM render failed: " + title_render_status
            assert len(title_downloads) == 1 and title_downloads[0].suggested_filename.endswith(".webm"), "Title WebM download did not complete."
            page.locator('[data-tool-tab="logo"]').click()
            assert page.locator("#panel-logo").is_visible()
            assert page.locator("#logoCanvas").count() == 1
            assert page.locator("#logoWebmExport").is_enabled()
            assert page.locator(".mode-btn").count() == 10, "All nine legacy motion studies and the identity sequence must remain selectable."
            mode_hashes = set()
            for mode in ("lock", "trace", "phase", "drift", "orbit", "comet", "raster", "fragment", "cascade", "identity"):
                page.locator(f'.mode-btn[data-mode="{mode}"]').click()
                assert page.locator("#stage").get_attribute("data-mode") == mode
                assert page.locator(f'.mode-btn[data-mode="{mode}"]').get_attribute("aria-pressed") == "true"
                page.wait_for_timeout(180)
                mode_hash = page.locator("#logoCanvas").evaluate("(c) => { const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let h=2166136261; for(let i=0;i<d.length;i+=4) h=Math.imul(h^d[i],16777619)>>>0; return h; }")
                mode_hashes.add(mode_hash)
            assert len(mode_hashes) >= 8, "Logo motion directions should produce distinct rendered frames."
            page.locator('[data-palette="signal"]').click()
            assert page.locator('[data-palette="signal"]').get_attribute("aria-pressed") == "true"
            page.locator("#logoTempo").evaluate("(el) => { el.value = '1.25'; el.dispatchEvent(new Event('input', { bubbles: true })); }")
            page.locator("#logoEnergy").evaluate("(el) => { el.value = '1.20'; el.dispatchEvent(new Event('input', { bubbles: true })); }")
            page.locator('.mode-btn[data-mode="trace"]').click()
            logo_downloads = []
            page.on("download", lambda download: logo_downloads.append(download))
            page.locator("#logoWebmExport").click()
            page.wait_for_function("(() => { const s=document.querySelector('#logoWebmStatus').textContent; return s.startsWith('READY') || s.startsWith('EXPORT FAILED') || s.startsWith('FRAME DEADLINE') || s.startsWith('TAB HIDDEN') || s.startsWith('FRAME-CONTROLLED') || s.startsWith('WEBM NOT') || s.startsWith('NO WEBM') || s.startsWith('KEEP THE LOGO') || s.startsWith('WEB CODECS'); })()", timeout=45000)
            logo_status = page.locator("#logoWebmStatus").inner_text()
            assert logo_status.startswith("READY") and "240 FRAMES" in logo_status, "Frame-controlled Logo WebM render failed: " + logo_status
            assert len(logo_downloads) == 1 and logo_downloads[0].suggested_filename == "eli-lab-logo-trace.webm", "Logo WebM download did not complete."
            assert not errors, "Browser JavaScript errors: " + " | ".join(errors)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
    print("local Title Studio, Countdown, 36 analogue scene plates, and ten Logo motion studies with frame-controlled WebM export verified.")


if __name__ == "__main__":
    main()
