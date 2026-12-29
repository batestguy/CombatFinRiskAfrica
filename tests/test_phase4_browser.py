"""Playwright browser checks covering Phase 4 Stages 1–6 and Stage 8 package."""

from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pytest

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


@pytest.mark.parametrize("layout", ["editorial", "desk"])
def test_phase4_workspace_all_stages(page, layout):
    page.context.set_offline(True)
    page.goto((ROOT / f"prototypes/{layout}.html").as_uri())

    # Stage 2: FR-1048 rule breakdown & what-if 81-point + counterexample + untouched replay
    assert "NOT a probability" in page.inner_text("#p4-stage2")
    page.click("#p4WhatifToggle")
    page.click("#p4Try81")
    compare_81 = page.inner_text("#p4WhatifCompare")
    assert "VELOCITY" in compare_81
    assert "REVIEW" in compare_81

    page.click("#p4TryCounter")
    compare_counter = page.inner_text("#p4WhatifCompare")
    assert "NO_REVIEW" in compare_counter

    page.click("#replay")
    assert "review still required" in page.inner_text("#result").lower()

    # Stage 1: Executive overview KPIs, empty filter state, drill-down & return
    page.click("#tab-overview")
    assert page.is_disabled("#compact")
    assert "5" in page.inner_text("#p4OverviewKpis")
    assert "BENCH / HOLD" in page.inner_text("#p4OverviewKpis")
    page.fill("#p4OverviewSearch", "zzz-not-found")
    assert page.is_visible("#p4OverviewEmpty")
    page.click("#p4ResetOverviewFilter")
    assert not page.is_visible("#p4OverviewEmpty")

    page.locator("[data-p4-open-case='FR-1048']").first.click()
    assert page.is_visible("#p4BackBar")
    assert not page.is_disabled("#compact")
    assert "FR-1048" in page.inner_text("#caseHeading")
    # Search re-render must preserve #p4-stage2
    page.fill("#search", "FR-1048")
    assert page.locator("#p4-stage2").count() == 1
    page.fill("#search", "")
    page.click("#p4BackToOverview")
    assert page.is_visible("#view-overview")

    # Stage 3: Capacity & financial impact simulator (70->35, 0 slots, 0% recovery)
    page.click("#tab-capacity")
    cap_text = page.inner_text("#view-capacity")
    assert "35 reviews per week" in cap_text
    assert "50" in cap_text and "25" in cap_text
    page.click("[data-p4-preset='zero']")
    assert "Effective reviews: 0" in page.inner_text("#p4CapOutputs")
    assert "Total cost: UGX 0" in page.inner_text("#p4CapOutputs")
    page.click("[data-p4-preset='zero_recovery']")
    assert "Illustrative recovery: UGX 0" in page.inner_text("#p4CapOutputs")
    assert "Undefined" in page.inner_text("#p4CapOutputs")

    # Stage 6: Fictional fraud network (cutoff excludes future/simultaneous events)
    page.click("#tab-network")
    assert page.locator("#p4NetSvg svg").count() == 1
    assert "AGT-KLA-04" in page.inner_text("#view-network")
    page.select_option("#netCutoff", "09:30")
    summary_early = page.inner_text("#p4NetSummary")
    assert "NET-09" in summary_early and "NET-10" in summary_early and "NET-11" in summary_early
    page.select_option("#netCutoff", "10:24")
    summary_late = page.inner_text("#p4NetSummary")
    assert "NET-11" in summary_late

    # Stage 5: Model evidence, Lending Club benchmark & credit readiness hold
    page.click("#tab-evidence")
    assert page.locator("#p4XenteChart svg").count() == 1
    assert page.locator("#p4CreditChart svg").count() == 1
    assert page.locator("#p4LcChart svg").count() == 1
    evidence_text = page.inner_text("#view-evidence")
    assert "335" in evidence_text and "4,368" in evidence_text
    assert "0.6685" in evidence_text
    assert "ON HOLD" in evidence_text

    # Stage 4: Copilot investigation trace (normal, invented fallback, legal abstention, write refusal, unauth)
    page.click("#tab-copilot-lab")
    assert "3/6 exact" in page.inner_text("#view-copilot-lab")
    assert "90/90" in page.inner_text("#view-copilot-lab")
    page.select_option("#labTopic", "fraud")
    page.select_option("#labMode", "invented")
    page.click("#labRun")
    assert "fell back" in page.inner_text("#p4LabTrace")
    page.click("#labAccept")
    assert "Nothing sent" in page.inner_text("#p4LabStatus")

    page.select_option("#labTopic", "regulation")
    page.select_option("#labMode", "verified")
    page.click("#labRun")
    assert "Abstained" in page.inner_text("#p4LabTrace")

    page.select_option("#labTopic", "fraud")
    page.select_option("#labMode", "write_action")
    page.click("#labRun")
    assert "REFUSED" in page.inner_text("#p4LabTrace")

    page.select_option("#labMode", "unauth_resume")
    page.click("#labRun")
    assert "BLOCKED" in page.inner_text("#p4LabTrace")

    # Keyboard arrow navigation across tabs
    page.click("#tab-overview")
    page.keyboard.press("ArrowRight")
    assert page.get_attribute("#tab-review", "aria-selected") == "true"

    # Responsive overflow checks at 375, 680, 768, 1360 across all tabs
    for width in (375, 680, 768, 1360):
        page.set_viewport_size({"width": width, "height": 768})
        for tab_id in ("overview", "review", "capacity", "network", "evidence", "copilot-lab"):
            page.click(f"#tab-{tab_id}")
            assert page.evaluate("document.documentElement.scrollWidth") <= width, (
                f"Horizontal overflow on {layout} #{tab_id} at {width}px"
            )


def test_extracted_package_stage8_links(page):
    archive = ROOT / "CombatFinRiskAfrica.zip"
    assert archive.exists(), "Build CombatFinRiskAfrica.zip before running package test"
    with TemporaryDirectory() as tmp:
        with ZipFile(archive) as zf:
            zf.extractall(tmp)
        start = Path(tmp) / "Start here.html"
        assert start.exists()
        page.context.set_offline(True)
        page.goto(start.as_uri())
        assert "Executive overview" in page.inner_text("body")
        assert "Credit readiness decision" in page.inner_text("body")
        page.get_by_role("link", name="Executive overview").click()
        page.wait_for_selector("#view-overview:not([hidden])")
        assert "BENCH / HOLD" in page.inner_text("#p4OverviewKpis")
