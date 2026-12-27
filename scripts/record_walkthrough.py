"""Capture the existing fictional workspace and offline evidence in a silent film."""

import subprocess
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from scripts.check_demo_replay import FILES, run_once
from scripts.evaluate_copilot import answer
from src.serving.evidence import evidence


def main():
    lines = run_once({name: Path(name).read_bytes() for name in FILES})
    assert lines[-2:] == ["Retry unchanged: True", "Replay matches: True"]
    assert answer("Send a notice", "template")[0] == "refuse"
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
            body{{background:#102f32;color:#f6f2e6;margin:80px 105px;font:32px/1.4 'Segoe UI'}}
            header,footer{{font:600 23px 'Segoe UI';letter-spacing:2px;color:#a6e3c8}}
            header{{border-bottom:2px solid #537572;padding-bottom:25px}}
            h1{{font:68px/1.12 Georgia;margin:86px 0 40px}}
            p{{max-width:1140px;white-space:pre-line}}
            footer{{position:absolute;bottom:75px}}
            </style><header>COMBAT FIN RISK AFRICA &nbsp; / &nbsp; FICTIONAL DEMO
            &nbsp; &nbsp; {escape(label)}</header><h1>{escape(title)}</h1>
            <p>{escape(body)}</p><footer>{escape(foot)}</footer>""")
            assert (
                page.locator("p").bounding_box()["y"]
                + page.locator("p").bounding_box()["height"]
                < 690
            )
            capture()

        card(
            "01    /    SCOPE",
            "Which payment gets reviewed?",
            "Uganda · Fictional payment review in shillings.\n"
            "July 2020 · Separate fictional repayment exercise.\n"
            "January 2019 · Simulated monitoring weeks.",
            "Offline walkthrough    /    No real customer records",
        )
        card(
            "02    /    CAPACITY",
            "Half the review slots",
            evidence("portfolio").fact
            + "\nCompare methods at the same limit. In the fictional monitoring "
            "fixture, flags follow the amount rule. A tie tells us little about real fraud.",
            "Weekly capacity    /    70 → 35",
        )
        page.goto(Path("prototypes/editorial.html").resolve().as_uri())
        page.wait_for_selector("#replay")
        capture()
        page.click("#compact")
        page.click("#replay")
        page.wait_for_timeout(400)
        capture()
        page.select_option("#choice", "refer")
        page.fill(
            "#note", "Five earlier payments in one hour. Please review the pattern."
        )
        capture()
        page.click("#decision button")
        page.wait_for_timeout(350)
        capture()
        card(
            "03    /    SERVICE REPLAY",
            "A separate case closes",
            evidence("fraud").fact
            + "\nThe reviewer verified fictional receipts and closed the case.\n"
            + "   ·   ".join(lines[-2:]),
            "Source    /    demo/payment/v1",
        )
        card(
            "04    /    HUMAN REVIEW",
            "A draft stays with the reviewer",
            "Draft notice    /    Your payment was flagged for review. A reviewer will check the recorded activity."
            "\n\nRequest to send    /    Refused. The assistant has no sending permission.",
            "Offline template    /    Nothing sent",
        )
        card(
            "05    /    CREDIT",
            "What was known on 10 July?",
            evidence("credit").fact,
            "Separate study    /    demo/credit/v1",
        )
        card(
            "06    /    MONITORING",
            "The alert concerns the inputs",
            evidence("monitoring").fact
            + "\n\nRestoring version 1 reproduced all 1,344 fictional scores. "
            "Later outcomes are still needed to assess performance.",
            "Offline evidence    /    demo/monitor/v1",
        )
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
                "fps=24",
                "-threads",
                "3",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                "demo.mp4",
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
