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
    from src.serving.evidence import evidence

    page.click("#copilotTrigger")
    assert "5 earlier payments" in page.inner_text("#caseBrief")
    page.get_by_text("Preview notice", exact=True).click()
    assert "Nothing sent" in page.inner_text("#caseBrief")
    for topic in ("credit", "fraud", "portfolio", "stress", "monitoring", "regulation"):
        page.select_option("#exampleTopic", topic)
        expected = evidence(topic)
        assert page.inner_text("#exampleText") == (
            expected.fact + " · " + (expected.citation or "No approved source")
        )
    page.keyboard.press("Escape")
    page.wait_for_selector("#copilotTrigger:focus")
    page.click("#compact")
    if path.endswith("editorial.html"):
        assert page.locator("#decision button").evaluate("e=>e.getBoundingClientRect().bottom") <= 768
    page.click("#jump")
    assert page.locator("#note:focus").count() == 1
    page.select_option("#choice", "refer")
    page.fill("#note", "x" * 300)
    page.locator(".entry").nth(1).click()
    assert not page.is_visible(".chart")
    assert not page.is_visible("#copilotTrigger")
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


@pytest.mark.parametrize("layout", ["editorial", "desk"])
def test_recorded_evidence(page, layout):
    page.context.set_offline(True)
    page.goto((ROOT / f"prototypes/{layout}.html").as_uri())
    page.evaluate("""() => {
        const starts = Array(5).fill("2020-01-01T09:59:59.999900Z");
        current.evidence.start = "2020-01-01T10:00:00Z";
        current.evidence.history = [...starts, current.evidence.start];
        current.eligible_history = starts;
        current.decision.reasons = ["AMOUNT", "ACTIVITY"];
        render();
    }""")
    assert "5 earlier payments" in page.inner_text(".chart")
    assert "09:59:59.999900 ×5" in page.text_content("#detail details")
    assert page.evaluate("""() => document.querySelector('.cluster').getBoundingClientRect().bottom
        < document.querySelector('.dot.current').getBoundingClientRect().top""")
    assert page.locator(".reason").count() == 1
    page.evaluate("""() => {
        current.evidence.history = Array(5).fill("2020-01-01T09:57:00Z");
        current.eligible_history = current.evidence.history;
        Object.assign(current.decision, {hits:["SCORER_UNAVAILABLE"], score:null,
            prior_count:null, reasons:[]});
        render();
    }""")
    assert "Scoring unavailable" in page.inner_text("#detail")
    assert "triggered a separate review rule" not in page.inner_text("#detail")
    for hit in ("LIST_MATCH", "VELOCITY"):
        page.evaluate("""hit => {
            current.evidence.amount = 1;
            if(hit==="LIST_MATCH")current.eligible_history=[];
            else current.eligible_history=current.evidence.history;
            Object.assign(current.decision,{hits:[hit], score:hit==="LIST_MATCH"?0:40,
                reasons:hit==="LIST_MATCH"?[]:["ACTIVITY"], prior_count:current.eligible_history.length});
            render();
        }""", hit)
        assert page.locator(".reason").count() == int(hit == "VELOCITY")
    page.fill("#note", "Outdated draft")
    page.select_option("#choice", "close")
    page.evaluate("() => {current.revision=2; render()}")
    assert not page.input_value("#note")
    assert not page.input_value("#choice")


def test_connected_recovery(page):
    with TemporaryDirectory() as directory, socket.socket() as sock:
        now = datetime.now(UTC)
        service = Review(Path(directory) / "review.db", lambda: now)
        payment = Payment.model_validate(dict(
            synthetic=True, payment_id="P1", customer="fixture", currency="UGX",
            amount=50000, start="2020-01-01T10:00:00Z",
            history=["2020-01-01T09:59:59.999900Z"] * 5 + ["2020-01-01T10:00:00Z"]))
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
            previous = page.locator("body").get_attribute("data-theme")
            assert previous
            page.reload()
            assert page.locator("#palette, #shade, #themeChoice").count() == 0
            assert page.locator("#pattern").evaluate(
                "el => getComputedStyle(el).opacity") == "0.22"
            assert page.locator("#brief").count() == 0
            assert page.locator("body").get_attribute("data-theme") != previous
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
            page.click("#copilotTrigger")
            page.wait_for_selector("#copilot[open]")
            assert "Authorized case replay" in page.inner_text("#caseBrief")
            assert "5 earlier payments" in page.inner_text("#caseBrief")
            page.click("#dismissCopilot")
            assert page.input_value("#note") == "Escalate receipts"
            now += timedelta(minutes=41)
            page.click("#reset")
            page.get_by_text("Overdue", exact=True).first.wait_for()
            page.wait_for_selector("#choice")
            assert page.input_value("#choice") == "refer"
            assert page.input_value("#note") == "Escalate receipts"
            page.click("#replay")
            page.get_by_text("Original matches.", exact=False).wait_for()
            page.route("**/queue", lambda route: route.abort())
            page.click("#decision button")
            page.wait_for_selector("#message.error")
            assert "Referral recorded" in page.inner_text("#message")
            assert "Queue" in page.inner_text("#message")
            assert not page.is_visible("#decision")
            page.unroute("**/queue")
            page.click("#reset")
            page.wait_for_selector("#choice")
            case = service.case(cid, "lead")
            assert case["state"] == "claimed"
            assert sum(e["kind"] == "refer" for e in case["events"]) == 1
            assert page.input_value("#choice") == ""
            page.select_option("#choice", "close")
            page.fill("#note", "Unsubmitted private note")
            service.case(cid, "lead", Action(action="takeover", rationale="Handover",
                                             revision=case["revision"]))
            page.click("#decision button")
            page.wait_for_selector("#message.error")
            assert not page.is_visible(".chart") and not page.is_visible("#decision")
            assert service.case(cid, "lead")["state"] == "claimed"
            page.route("**/queue", lambda route: route.abort())
            page.click("#reset")
            page.get_by_text("Failed to fetch", exact=False).wait_for()
            assert not page.is_visible(".chart") and not page.is_visible("#decision")
            page.unroute("**/queue")
            service.case(cid, "lead", Action(action="release", rationale="Reassign",
                                             revision=service.case(cid, "lead")["revision"]))
            page.click("#reset")
            page.wait_for_selector("#choice option[value=claim]", state="attached")
            assert not page.input_value("#note")
            page.fill("#note", "Draft claim")
            service.case(cid, "r1", Action(action="claim", rationale="Other tab",
                                           revision=service.case(cid, "lead")["revision"]))
            page.click("#reset")
            page.wait_for_selector(".chart")
            assert page.input_value("#choice") == ""
            assert not page.input_value("#note")

            # A request that never arrived must not be described as saved.
            page.route("**/action", lambda route: route.abort())
            page.select_option("#choice", "refer")
            page.fill("#note", "Request never delivered")
            page.click("#decision button")
            page.get_by_text("Save unconfirmed", exact=False).wait_for()
            page.unroute("**/action")
            page.click("#reset")
            page.get_by_text("No receipt found", exact=False).wait_for()
            assert not page.locator(".events li").filter(has_text="Request never delivered").count()
            assert page.input_value("#note") == "Request never delivered"

            # Save reaches the service, but the client never sees the response.
            def drop_acknowledgement(route):
                assert route.fetch().ok
                route.abort()

            page.route("**/action", drop_acknowledgement)
            page.select_option("#choice", "refer")
            page.fill("#note", "Verify after lost response")
            page.click("#decision button")
            page.get_by_text("Save unconfirmed", exact=False).wait_for()
            page.unroute("**/action")
            page.click("#reset")
            page.wait_for_selector(".chart")
            assert page.input_value("#choice") == ""
            assert not page.input_value("#note")
            assert page.locator(".events li").filter(has_text="Verify after lost response").count() == 1
            assert "Referral recorded" in page.inner_text("#message")

            for action, confirmed in (("release", "Returned to queue"), ("close", "Closed")):
                page.route("**/action", drop_acknowledgement)
                page.select_option("#choice", action)
                page.fill("#note", "Confirm using receipt")
                page.click("#decision button")
                page.get_by_text("Save unconfirmed", exact=False).wait_for()
                page.unroute("**/action")
                page.click("#reset")
                page.locator("#message").filter(has_text=confirmed).wait_for()
                assert not page.is_visible(".chart")
                if action == "release":
                    page.fill("#note", "Claim again")
                    page.click("#decision button")
                    page.wait_for_selector(".chart")
            assert service.case(cid, "lead")["state"] == "closed"
        finally:
            server.should_exit = True
            worker.join(5)
