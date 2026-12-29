"""Capture the updated Phase 4 6-tab workspace in a silent 1-minute film."""

import subprocess
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from scripts.check_demo_replay import FILES, run_once


def main():
    lines = run_once({name: Path(name).read_bytes() for name in FILES})
    assert lines[-2:] == ["Retry unchanged: True", "Replay matches: True"]
    with TemporaryDirectory() as folder, sync_playwright() as api:
        browser = api.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 810})
        page.context.set_offline(True)
        frames = []

        def capture():
            path = Path(folder) / f"{len(frames):02}.png"
            page.screenshot(path=path)
            frames.append(path)

        def card(label, title, body, foot):
            page.goto("about:blank")
            page.set_content(f"""<style>
            body{{background:#102f32;color:#f6f2e6;margin:80px 105px;font:31px/1.4 'Segoe UI'}}
            header,footer{{font:600 22px 'Segoe UI';letter-spacing:2px;color:#a6e3c8}}
            header{{border-bottom:2px solid #537572;padding-bottom:22px}}
            h1{{font:64px/1.12 Georgia;margin:76px 0 36px}}
            p{{max-width:1180px;white-space:pre-line}}
            footer{{position:absolute;bottom:70px}}
            </style><header>COMBATFINRISKAFRICA &nbsp; / &nbsp; PHASE 4
            &nbsp; &nbsp; {escape(label)}</header><h1>{escape(title)}</h1>
            <p>{escape(body)}</p><footer>{escape(foot)}</footer>""")
            capture()

        card(
            "01  /  OVERVIEW",
            "End-to-end risk intelligence",
            "GitHub Pages runs the instant offline 6-tab demo.\n"
            "Render free tier hosts an isolated per-visitor SQLite backend.\n"
            "Every number traces to its source report or fictional fixture.",
            "batestguy.github.io/CombatFinRiskAfrica  ·  combatfinrisk-sandbox.onrender.com",
        )
        page.goto(Path("prototypes/editorial.html").resolve().as_uri() + "#overview")
        page.wait_for_selector("#view-overview:not([hidden])")
        capture()

        page.click("#tab-review")
        page.wait_for_selector("#p4WhatifToggle")
        page.click("#p4WhatifToggle")
        page.click("#p4Try81")
        page.click("#replay")
        page.wait_for_timeout(300)
        page.locator("#p4-stage2").scroll_into_view_if_needed()
        capture()

        page.click("#tab-capacity")
        page.wait_for_selector("#p4CapChart svg")
        capture()

        page.click("#tab-network")
        page.wait_for_selector("#p4NetSvg svg")
        capture()

        page.click("#tab-evidence")
        page.wait_for_selector("#p4LcChart svg")
        page.locator("#p4LcChart").scroll_into_view_if_needed()
        capture()

        page.click("#tab-copilot-lab")
        page.wait_for_selector("#p4LabTrace")
        page.select_option("#labMode", "invented")
        page.click("#labRun")
        capture()

        card(
            "02  /  CREDIT BENCHMARK",
            "Hold local loans; validate on 1.35M",
            "SuperLender (Nigeria inferred): ON HOLD — 335/4,368 15-day loans only.\n"
            "Lending Club US (CC BY 4.0): Train ≤2014 · Cal 2015 · Test 2016–2018.\n"
            "LightGBM AUC 0.6685 vs Logistic 0.6659 · D1 6.66% → D10 42.66%.",
            "US benchmark does not transfer to Nigeria  ·  Zenodo 10.5281/zenodo.11295916",
        )
        card(
            "03  /  LIVE COPILOT",
            "3/6 exact · 3/6 reverted · 0/6 leaked",
            "DeepSeek Flash live 6-topic probe (29 Dec 2026 off-peak).\n"
            "Actual spend: $0.000692 (8 calls) · $1.2602 held / $2.00 cap.\n"
            "Strict schema & exact-fact validation blocks altered drafts.",
            "Offline templates 90/90 ($0)  ·  Legal questions abstain",
        )
        page.goto(Path("docs/system_architecture.html").resolve().as_uri())
        page.wait_for_timeout(200)
        capture()

        browser.close()
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-y",
                "-framerate",
                "1/6",
                "-i",
                str(Path(folder) / "%02d.png"),
                "-vf",
                "fps=12",
                "-threads",
                "3",
                "-c:v",
                "libx264",
                "-crf",
                "28",
                "-preset",
                "medium",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                "demo.mp4",
            ],
            check=True,
        )
    print(f"demo.mp4 rebuilt ({Path('demo.mp4').stat().st_size} bytes)")


if __name__ == "__main__":
    main()
