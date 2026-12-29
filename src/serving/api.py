"""Local demo only. No network providers or payment actions."""
import os
import secrets
import logging
from collections import deque
from math import ceil
from pathlib import Path
from time import perf_counter

from pydantic import TypeAdapter, ValidationError
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

from .review import Action, Identifier, Payment, Review

key_type = TypeAdapter(Identifier)


def create_app(service=None, credentials=None):
    timings = deque(maxlen=1000)
    def authenticate(request):
        keys = credentials if credentials is not None else {
            name: os.getenv("DEMO_" + name.upper()) for name in ("r1", "r2", "lead", "ingress")
        }
        header = request.headers.get("authorization", "")
        matches = [name for name, value in keys.items()
                   if value and secrets.compare_digest(header.encode(), ("Bearer "+value).encode())]
        if len(matches) != 1:
            raise HTTPException(401)
        return matches[0]

    async def endpoint(request: Request):
        nonlocal service
        started = perf_counter()
        actor = authenticate(request)
        scoring = request.method == "POST" and "cid" not in request.path_params
        if (actor == "ingress") != scoring:
            raise HTTPException(403)
        if service is None:
            directory = Path("data/private")
            directory.mkdir(parents=True, exist_ok=True)
            service = Review(directory / "demo.sqlite3", pause=os.getenv("DEMO_PAUSE") == "1")
        cid = request.path_params.get("cid")
        action_id = request.path_params.get("action_id")
        try:
            if request.method == "POST":
                data = await request.body()
                if len(data) > 500000:
                    raise HTTPException(413)
                if cid:
                    action = Action.model_validate_json(data)
                    result = await run_in_threadpool(service.case, cid, actor, action)
                else:
                    key = key_type.validate_python(request.headers.get("idempotency-key"))
                    result = await run_in_threadpool(service.score, key, Payment.model_validate_json(data))
            elif cid:
                result = await run_in_threadpool(service.case, cid, actor,
                                                 replay=request.url.path.endswith(("/replay", "/brief")))
                if request.url.path.endswith("/brief"):
                    from .evidence import case_brief
                    result = case_brief(result)
            elif action_id is not None:
                result = await run_in_threadpool(service.action_receipt, action_id, actor)
            else:
                result = await run_in_threadpool(service.queue, actor)
                result["viewer"] = actor
        except ValidationError:
            raise HTTPException(422) from None
        elapsed = (perf_counter()-started)*1000
        if scoring:
            timings.append(elapsed)
            if len(timings) >= 100:
                sample = sorted(timings)
                logging.getLogger("uvicorn.error").info(
                    "Demo score handler p99_ms=%.3f n=%d",
                    sample[ceil(len(sample)*0.99)-1], len(sample))
        payload = result if action_id is not None else {"demo": True, **result}
        return JSONResponse(payload, headers={
            "Cache-Control": "no-store", "Server-Timing": f"app;dur={elapsed:.3f}"})

    def health(request):
        return JSONResponse(
            {"status": "ok", "mode": "fictional-demo", "service": "payment-review"},
            headers={"Cache-Control": "no-store"},
        )

    def api_docs(request):
        html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>API Reference · CombatFinRiskAfrica (Fictional Demo)</title>
<style>
body{margin:0;font:15px/1.55 "Segoe UI",Arial,sans-serif;color:#152e28;background:#f6f4ed}
header{background:#073e32;color:white;padding:18px 5%;border-bottom:3px solid #bc8848}
main{max-width:960px;margin:24px auto;padding:0 5%}
table{width:100%;border-collapse:collapse;background:white;border:1px solid #d8dfdd;margin:16px 0}
th,td{padding:10px 12px;border-bottom:1px solid #d8dfdd;text-align:left;vertical-align:top}
th{background:#e8f4ec}code{background:#eef2f0;padding:1px 5px;border-radius:4px;font-size:13px}
.note{background:#e8f4ec;border-left:4px solid #006447;padding:12px 16px;margin:16px 0}
</style></head><body>
<header><strong>CombatFinRiskAfrica</strong> · Fictional Payment Review API</header>
<main>
<h1>Endpoints and access rules</h1>
<div class="note">Fictional demo only. No real payments, customer records, private model artifacts, or paid AI calls are processed.</div>
<table>
<thead><tr><th>Method &amp; path</th><th>Role required</th><th>Purpose</th></tr></thead>
<tbody>
<tr><td><code>GET /</code></td><td>Public</td><td>Serves the bundled payment review interface.</td></tr>
<tr><td><code>GET /health</code></td><td>Public</td><td>Returns service health status and fictional mode marker.</td></tr>
<tr><td><code>GET /docs</code></td><td>Public</td><td>Serves this offline self-contained API reference.</td></tr>
<tr><td><code>POST /score</code></td><td><code>DEMO_INGRESS</code></td><td>Scores a synthetic payment with required <code>Idempotency-Key</code>.</td></tr>
<tr><td><code>GET /queue</code></td><td><code>r1</code>, <code>r2</code>, <code>lead</code></td><td>Lists open cases ordered by earliest deadline then ID.</td></tr>
<tr><td><code>GET /case/{cid}/status</code></td><td>Owner or <code>lead</code></td><td>Reads case evidence, eligible history, revision, and timeline.</td></tr>
<tr><td><code>GET /case/{cid}/replay</code></td><td>Owner or <code>lead</code></td><td>Replays frozen rules at original threshold and threshold 81.</td></tr>
<tr><td><code>GET /case/{cid}/brief</code></td><td>Owner or <code>lead</code></td><td>Read-only draft brief from verified replay. Sends nothing.</td></tr>
<tr><td><code>POST /case/{cid}/action</code></td><td>Authorized actor</td><td>Applies <code>claim</code>, <code>release</code>, <code>refer</code>, <code>close</code>, or <code>takeover</code> with optimistic <code>revision</code> and optional <code>action_id</code>.</td></tr>
<tr><td><code>GET /action/{action_id}/receipt</code></td><td>Original role</td><td>Confirms whether an action with <code>action_id</code> was recorded.</td></tr>
<tr><td><code>POST /admin/reset</code></td><td><code>lead</code> + <code>DEMO_ALLOW_RESET=1</code></td><td>Disabled by default. Clears fictional demo cases when explicitly enabled.</td></tr>
</tbody>
</table>
</main></body></html>"""
        return HTMLResponse(html, headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": (
                "default-src 'none'; style-src 'unsafe-inline'; "
                "frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
            ),
        })

    async def admin_reset(request: Request):
        nonlocal service
        actor = authenticate(request)
        if os.getenv("DEMO_ALLOW_RESET") != "1" or actor != "lead":
            raise HTTPException(403)
        if service is None:
            directory = Path("data/private")
            directory.mkdir(parents=True, exist_ok=True)
            service = Review(directory / "demo.sqlite3", pause=os.getenv("DEMO_PAUSE") == "1")
        result = await run_in_threadpool(service.reset_demo)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})

    def dashboard(request):
        # Enable only the bundled public design. Standalone previews stay offline.
        template = Path(__file__).resolve().parents[2] / "prototypes" / "editorial.html"
        html = template.read_text(encoding="utf-8").replace(
            'data-service="offline"', 'data-service="local"', 1
        ).replace("connect-src 'none'", "connect-src 'self'", 1)
        return HTMLResponse(html, headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": (
                "default-src 'none'; img-src data:; script-src 'unsafe-inline'; "
                "style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; "
                "base-uri 'none'; form-action 'none'"
            ),
        })

    return Starlette(routes=[
        Route("/", dashboard),
        Route("/health", health),
        Route("/docs", api_docs),
        Route("/admin/reset", admin_reset, methods=["POST"]),
        Route("/case/{cid}/brief", endpoint),
        Route("/score", endpoint, methods=["POST"]),
        Route("/queue", endpoint),
        Route("/case/{cid}/status", endpoint),
        Route("/case/{cid}/replay", endpoint),
        Route("/case/{cid}/action", endpoint, methods=["POST"]),
        Route("/action/{action_id}/receipt", endpoint),
    ])


app = create_app()
