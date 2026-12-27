"""Generate a local, read-only DeepSeek development result. Offline by default."""

import argparse
import sqlite3
from contextlib import closing
from html import escape
from pathlib import Path

from scripts.evaluate_copilot import DEVELOPMENT_PROMPT
from src.copilot import ledger, provider
from src.copilot.questions import QUESTIONS
from src.serving.evidence import evidence

OUTPUT = Path(__file__).resolve().parents[1] / "data/private/ui-preview/deepseek.html"


def hold_reason():
    try:
        uri = ledger.PILOT.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            pending, total = db.execute(
                "SELECT count(*) FILTER (WHERE status != 'settled'), "
                "coalesce(sum(held),0) FROM calls"
            ).fetchone()
    except sqlite3.Error:
        return "The original budget record is unavailable."
    if pending:
        return "Billing review required. The previous request has no verified cost."
    if total + ledger.RESERVE > ledger.LIMIT:
        return "Insufficient budget for another request."
    if not ledger.in_window(ledger.now()):
        return "The verified pricing window has ended."
    return None


def preview(live=False):
    expected = evidence("credit")
    draft = expected
    reason = hold_reason()
    charge = None
    if reason is None and live:
        index = QUESTIONS.index((DEVELOPMENT_PROMPT, "credit"))
        draft, reason, charge = provider.pilot(index)
        if draft != expected or charge is None:
            reason = reason or "Unverified response or usage."
    elif reason is None:
        reason = "Offline preview. No request made."
    verified = reason is None and charge is not None
    label = "Verified DeepSeek response" if verified else "Offline template"
    status = reason or f"{ledger.VERSION} · Fact and source matched"
    price = (
        "No verified cost shown" if charge is None
        else f"Calculated attempt cost from reported usage · USD {charge / 1e9:.9f}"
    )
    result = draft if verified else expected
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>DeepSeek Flash · Risk Intelligence Copilot</title>
<style>
body{{margin:0;color:#322137;background:#f7f1f9;font:17px/1.55 'Segoe UI',sans-serif}}
header{{background:#43213d;color:white;border-bottom:4px solid #55bba3;padding:20px 6%}}
main{{max-width:760px;margin:5vh auto;padding:0 6%}}
h1{{font:normal clamp(30px,5vw,46px)/1.1 Georgia;margin:16px 0 28px}}
article{{background:white;padding:clamp(16px,4vw,32px);border-radius:12px}}
small,strong{{color:#046355}} aside{{background:#e2f3f0;border-left:4px solid #046355;padding:14px;margin:20px 0}}
footer{{font-size:14px;margin-top:18px}}
</style><header><b>CombatFinRiskAfrica</b> &nbsp; / &nbsp; Risk Intelligence Copilot</header>
<main><small>DEEPSEEK FLASH &nbsp; / &nbsp; FICTIONAL CREDIT EXAMPLE</small>
<h1>{escape(DEVELOPMENT_PROMPT)}</h1>
<article><strong>{label}</strong><p>{escape(result.fact)}</p>
<small>Source · {escape(result.citation)}</small></article>
<aside>{escape(status)}<br>{price}</aside>
<footer>Generated {ledger.now():%d %b %Y · %H:%M UTC} · Read-only snapshot<br>
This test checks whether the model returns the supplied fact and source exactly.
No payment case or reviewer note is sent. Refreshing this page makes no request.</footer></main></html>"""
    return page, verified


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--live", action="store_true", help="Attempt one paid development question after billing clearance")
    args = parser.parse_args()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    page, verified = preview(args.live)
    OUTPUT.write_text(page, encoding="utf-8")
    print("Verified DeepSeek response" if verified else "Offline template")
    if args.live and not verified:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
