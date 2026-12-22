"""Optional local browser checks. Only disposable synthetic cases are used."""
import secrets
import socket
import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
import uvicorn

from src.serving.api import create_app
from src.serving.review import Action, Payment, Review

browser_api = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def browser():
    with browser_api.sync_playwright() as p:
        try:
            engine = p.chromium.launch(channel="msedge", headless=True)
        except browser_api.Error:
            if not Path(p.chromium.executable_path).exists():
                pytest.skip("Install Edge or Playwright Chromium for browser checks")
            engine = p.chromium.launch(headless=True)
        yield engine
        engine.close()


@pytest.fixture
def page(browser):
    tab = browser.new_page(viewport={"width": 1360, "height": 768})
    tab.set_default_timeout(5000)
    yield tab
    tab.close()


@pytest.mark.parametrize("path", ["payment_review.html", "prototypes/editorial.html",
                                  "prototypes/desk.html"])
def test_offline_review(page, path):
    page.context.set_offline(True)
    page.goto((ROOT / path).as_uri())
    assert page.locator(".entry").count() == 5
    assert not page.is_visible("#connect")
    assert "Frequent payments" in page.locator(".entry").first.inner_text()
    page.click("#compact")
    if path.endswith("editorial.html"):
        assert page.locator("#decision button").evaluate("e=>e.getBoundingClientRect().bottom") <= 768
    page.click("#jump")
    assert page.locator("#note:focus").count() == 1
    page.select_option("#choice", "refer")
    page.fill("#note", "x" * 300)
    page.locator(".entry").nth(1).click()
    assert not page.is_visible(".chart")
    page.locator(".entry").first.click()
    assert page.input_value("#choice") == "refer"
    assert page.input_value("#note") == "x" * 300
    page.fill("#search", "absent")
    assert not page.is_visible("#decision")
    page.fill("#search", "")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    page.wait_for_selector("#caseHeading:focus")
    page.click("#backQueue")
    assert page.locator(".entry:focus").count() == 1
    assert page.input_value("#choice") == "refer"
    page.click("#decision button")
    page.click("#detail summary")
    assert page.locator(".events li").filter(has_text="refer").count() == 1
    assert page.locator("#decision").count() == 1
    for width in (375, 680, 768, 1360):
        page.set_viewport_size({"width": width, "height": 768})
        assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_connected_recovery(page):
    with TemporaryDirectory() as directory, socket.socket() as sock:
        now = datetime.now(UTC)
        service = Review(Path(directory) / "review.db", lambda: now)
        payment = Payment.model_validate(dict(
            synthetic=True, payment_id="P1", customer="fixture", currency="UGX",
            amount=50000, start="2020-01-01T10:00:00Z",
            history=["2020-01-01T09:59:00Z"] * 5 + ["2020-01-01T10:00:00Z"]))
        cid = service.score("demo", payment)["case_id"]
        token = secrets.token_urlsafe()
        sock.bind(("127.0.0.1", 0))
        app = create_app(service, {"r1": token})
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", access_log=False))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        try:
            deadline = time.monotonic() + 5
            while not server.started and worker.is_alive() and time.monotonic() < deadline:
                time.sleep(0.02)
            assert server.started
            page.goto("http://127.0.0.1:" + str(sock.getsockname()[1]))
            assert page.locator(".photos:visible img").count() == 2
            assert page.locator(".photos:visible img").evaluate_all(
                "images=>images.every(img=>img.naturalWidth>0)")
            assert page.input_value("#shade") == "22"
            assert page.locator("#brief").count() == 0
            assert page.locator("body").get_attribute("data-theme") == "Palm & Plum"
            page.click("#connect")
            page.fill("#secret", token)
            page.click("#sign .primary")
            page.wait_for_selector("#choice option[value=claim]", state="attached")
            page.fill("#note", "Claim for review")
            page.click("#decision button")
            page.wait_for_selector(".cluster")
            assert page.inner_text(".cluster") == "×5"
            assert "×5" in page.text_content("#detail details")
            page.select_option("#choice", "refer")
            page.fill("#note", "Escalate receipts")
            now += timedelta(minutes=41)
            page.click("#reset")
            page.get_by_text("Overdue", exact=True).first.wait_for()
            page.wait_for_selector("#choice")
            assert page.input_value("#choice") == "refer"
            assert page.input_value("#note") == "Escalate receipts"
            page.click("#replay")
            page.get_by_text("Original matches.", exact=False).wait_for()
            page.click("#decision button")
            page.get_by_text("Referral recorded", exact=False).wait_for()
            case = service.case(cid, "lead")
            assert case["state"] == "claimed"
            assert sum(e["kind"] == "refer" for e in case["events"]) == 1
            assert page.input_value("#choice") == ""
            page.select_option("#choice", "close")
            page.fill("#note", "Unsubmitted private note")
            service.case(cid, "lead", Action(action="takeover", rationale="Handover"))
            page.click("#decision button")
            page.wait_for_selector("#message.error")
            assert not page.is_visible(".chart") and not page.is_visible("#decision")
            assert service.case(cid, "lead")["state"] == "claimed"
            page.route("**/queue", lambda route: route.abort())
            page.click("#reset")
            page.get_by_text("Failed to fetch", exact=False).wait_for()
            assert not page.is_visible(".chart") and not page.is_visible("#decision")
            page.unroute("**/queue")
            service.case(cid, "lead", Action(action="release", rationale="Reassign"))
            page.click("#reset")
            page.wait_for_selector("#choice option[value=claim]", state="attached")
            assert not page.input_value("#note")
            page.fill("#note", "Draft claim")
            service.case(cid, "r1", Action(action="claim", rationale="Other tab"))
            page.click("#reset")
            page.wait_for_selector(".chart")
            assert page.input_value("#choice") == ""
            assert not page.input_value("#note")
        finally:
            server.should_exit = True
            worker.join(5)
