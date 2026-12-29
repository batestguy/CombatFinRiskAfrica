"""Build the offline presentation from named assets only, using markdown-it-py 4.2.0."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from markdown_it import MarkdownIt


ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "CombatFinRiskAfrica.zip"
ASSETS = {
    "Payment review.html": "prototypes/editorial.html",
    "Investigation desk.html": "prototypes/desk.html",
    "Architecture.html": "docs/system_architecture.html",
    "Walkthrough.mp4": "demo.mp4",
    "Slides.pdf": "docs/interview.pdf",
    "Presenter.pptx": "docs/interview.pptx",
}
REPORTS = {
    "Decision brief": "reports/decision_brief.md",
    "Metric inventory (Phase 4)": "docs/phase4_metric_inventory.md",
    "Credit benchmark (Lending Club)": "reports/credit_benchmark.md",
    "Credit readiness decision": "reports/credit_readiness_decision.md",
    "Fraud network assessment": "reports/fraud_network_assessment.md",
    "Hosted demo (Render free tier)": "docs/stage7_hosted_demo_proposal.md",
    "Assistant evaluation": "reports/ai_evaluation.md",
    "Stress scenarios": "reports/stress_test_report.md",
    "Monitoring rehearsal": "reports/synthetic_monitoring.md",
    "Recovery guide": "docs/runbook.md",
}


def presentation():
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    # Keep citations readable without links to files outside the archive.
    md.renderer.rules["link_open"] = lambda *args: ""
    md.renderer.rules["link_close"] = lambda *args: ""
    sections = []
    for title, source in REPORTS.items():
        content = md.render((ROOT / source).read_text(encoding="utf-8"))
        sections.append(f"<details><summary>{title}</summary><article>{content}</article></details>")
    credits = (ROOT / "docs/release_review.md").read_text(encoding="utf-8")
    credits = credits.split("## Recording credits", 1)[1]
    sections.append("<details><summary>Photograph credits</summary>" +
                    MarkdownIt().render(credits) + "</details>")
    return (ROOT / "docs/presentation.html").read_text(encoding="utf-8").replace(
        "<!-- reports -->", "".join(sections)
    )


def main():
    with ZipFile(DESTINATION, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("Start here.html", presentation())
        for name, source in ASSETS.items():
            archive.write(ROOT / source, name)
    with ZipFile(DESTINATION) as archive:
        if archive.testzip() or set(archive.namelist()) != set(ASSETS) | {"Start here.html"}:
            raise RuntimeError("Unexpected delivery archive")
    print(DESTINATION.name)


if __name__ == "__main__":
    main()
