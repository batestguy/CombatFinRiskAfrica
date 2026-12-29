"""Per-visitor ephemeral SQLite sandbox for the free-tier hosted demo (Stage 7).

Each visitor receives a distinct session ID, fresh role tokens, and an isolated
temporary SQLite database seeded with five canonical fictional cases. Zero
private data, paid AI keys, or real payment actions are ever accessible.
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path
import secrets
import threading
import time
from typing import Callable

from pydantic import TypeAdapter, ValidationError
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

from .evidence import case_brief
from .review import Action, Identifier, Payment, Review

key_type = TypeAdapter(Identifier)
SESSION_HEADER = "x-sandbox-session"

# Canonical fictional fixture matching payment_review.html (14 Jan 2026 10:24 UTC).
SEED_BASE = datetime(2026, 1, 14, 10, 24, tzinfo=UTC)
SEED_CASES = (
    ("FR-1048", 125000, (55, 37, 16, 12, 3), 4, False, True),
    ("FR-1049", 37500, (52, 46, 30, 19, 8, 2), 8, False, False),
    ("FR-1050", 82000, (43, 22, 9), 13, False, False),
    ("FR-1051", 18000, (), 17, True, False),
    ("FR-1052", 210000, (49, 31, 12, 4), 24, False, False),
)


def _seed_review(db_path: Path, now_fn: Callable[[], datetime]) -> Review:
    """Create a fresh SQLite Review store seeded with the five fictional cases."""
    service = Review(db_path, clock=now_fn)
    claimed_cid = None
    for pid, amount, mins, left, listed, should_claim in SEED_CASES:
        start = SEED_BASE - timedelta(minutes=30 - left)
        payment = Payment(
            synthetic=True,
            payment_id=pid,
            customer=f"CUST-{pid}",
            currency="UGX",
            amount=amount,
            start=start.isoformat(),
            history=[(start - timedelta(minutes=m)).isoformat() for m in mins],
            listed=listed,
        )
        # Ensure payment.start <= clock during deterministic seeding.
        prev_clock = service.clock
        service.clock = lambda s=start: s
        result = service.score(f"seed-{pid}", payment)
        service.clock = prev_clock
        if should_claim and result["case_id"]:
            claimed_cid = result["case_id"]
    if claimed_cid:
        # Claim earliest case as r1 for an immediately inspectable demo case.
        try:
            q = service.queue("r1")
            first_cid = q["cases"][0]["decision"]["case_id"] if q["cases"] else None
            if first_cid:
                service.case(
                    first_cid,
                    "r1",
                    Action(
                        action="claim",
                        rationale="Seeded fictional assignment for demo walkthrough.",
                        revision=0,
                    ),
                )
        except HTTPException:
            pass
    return service


class SandboxManager:
    """Manages bounded, expiring per-visitor fictional SQLite sessions."""

    def __init__(
        self,
        root_dir: Path,
        max_sessions: int = 64,
        ttl_seconds: int = 1800,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.root_dir = Path(root_dir)
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self.max_sessions = max_sessions
        self.ttl_seconds = ttl_seconds
        self.clock = clock
        self._lock = threading.Lock()
        self._sessions: dict[str, dict] = {}

    def _delete_entry(self, sid: str) -> None:
        entry = self._sessions.pop(sid, None)
        if entry:
            path: Path = entry["path"]
            for suffix in ("", "-wal", "-shm"):
                p = Path(f"{path}{suffix}")
                if p.exists():
                    try:
                        p.unlink()
                    except OSError:
                        pass

    def _evict_locked(self, now_ts: float) -> None:
        expired = [
            sid
            for sid, info in self._sessions.items()
            if now_ts - info["last_seen"] > self.ttl_seconds
        ]
        for sid in expired:
            self._delete_entry(sid)
        while len(self._sessions) >= self.max_sessions:
            oldest = min(self._sessions, key=lambda k: self._sessions[k]["last_seen"])
            self._delete_entry(oldest)

    def create_session(self) -> dict:
        with self._lock:
            now_ts = time.monotonic()
            self._evict_locked(now_ts)
            sid = secrets.token_hex(16)
            tokens = {
                role: secrets.token_urlsafe(24)
                for role in ("r1", "r2", "lead", "ingress")
            }
            db_path = self.root_dir / f"{sid}.sqlite3"
            service = _seed_review(db_path, self.clock)
            self._sessions[sid] = {
                "path": db_path,
                "tokens": tokens,
                "created": now_ts,
                "last_seen": now_ts,
                "service": service,
            }
            return {
                "demo": True,
                "session_id": sid,
                "tokens": tokens,
                "ttl_seconds": self.ttl_seconds,
                "cases": len(SEED_CASES),
            }

    def resolve(self, sid: str, auth_header: str) -> tuple[Review, str]:
        if not sid or len(sid) != 32:
            raise HTTPException(401)
        with self._lock:
            now_ts = time.monotonic()
            info = self._sessions.get(sid)
            if not info or now_ts - info["last_seen"] > self.ttl_seconds:
                if info:
                    self._delete_entry(sid)
                raise HTTPException(401)
            matches = [
                role
                for role, tok in info["tokens"].items()
                if secrets.compare_digest(
                    auth_header.encode(), ("Bearer " + tok).encode()
                )
            ]
            if len(matches) != 1:
                raise HTTPException(401)
            info["last_seen"] = now_ts
            return info["service"], matches[0]

    def reset_session(self, sid: str, auth_header: str) -> dict:
        _, actor = self.resolve(sid, auth_header)
        if actor not in ("r1", "lead"):
            raise HTTPException(403)
        with self._lock:
            info = self._sessions.get(sid)
            if not info:
                raise HTTPException(401)
            path: Path = info["path"]
            for suffix in ("", "-wal", "-shm"):
                p = Path(f"{path}{suffix}")
                if p.exists():
                    try:
                        p.unlink()
                    except OSError:
                        pass
            info["service"] = _seed_review(path, self.clock)
            info["last_seen"] = time.monotonic()
        return {"demo": True, "reset": True, "cases": len(SEED_CASES)}


SANDBOX_CLIENT_BAR = r"""
<style>
#sbBar{display:flex;flex-wrap:wrap;align-items:center;gap:10px;padding:10px max(4%,calc((100% - 1340px)/2));background:#102b37;color:#eef6f5;font:13px/1.4 "Segoe UI",Arial,sans-serif;border-bottom:2px solid #55bba3}
#sbBar button{padding:5px 11px;font-size:12px;border-radius:6px;border:1px solid #8adbc2;background:#006447;color:#fff;font-weight:600;cursor:pointer}
#sbBar button.alt{background:transparent;color:#dff7ee;border-color:#78a0a8}
#sbBar button:disabled{opacity:.55;cursor:default}
#sbStatus{margin-left:auto;font-size:12px;color:#b9f4d9}
</style>
<div id="sbBar" role="region" aria-label="Interactive backend sandbox controls">
  <strong>Interactive SQLite sandbox</strong>
  <span>Each visitor gets a private temporary database (auto-expires after 30 min idle).</span>
  <button type="button" id="sbStartR1">Start live session (R1)</button>
  <button type="button" id="sbStartLead" class="alt">Start as Lead</button>
  <button type="button" id="sbReset" class="alt" hidden>Reset my sandbox</button>
  <span id="sbStatus" role="status">Offline preview active</span>
</div>
<script>
(()=>{
  "use strict";
  let sid = null, tokens = null;
  const origFetch = window.fetch.bind(window);
  window.fetch = (input, init = {}) => {
    const url = typeof input === "string" ? input : input.url;
    if (sid && /^\/(queue|score|case|action|sandbox\/reset)/.test(url)) {
      const headers = new Headers(init.headers || {});
      headers.set("X-Sandbox-Session", sid);
      return origFetch(input, {...init, headers});
    }
    return origFetch(input, init);
  };
  const statusEl = document.getElementById("sbStatus");
  const resetBtn = document.getElementById("sbReset");
  async function startRole(role) {
    statusEl.textContent = "Creating isolated session…";
    try {
      if (!sid) {
        const res = await origFetch("/sandbox/session", {method: "POST", cache: "no-store"});
        if (!res.ok) throw Error("Could not start sandbox");
        const data = await res.json();
        sid = data.session_id;
        tokens = data.tokens;
      }
      resetBtn.hidden = false;
      key = tokens[role];
      tab = "Open";
      drafts = {};
      await refresh();
      statusEl.textContent = `Live sandbox · ${role.toUpperCase()} · session ${sid.slice(0, 8)}`;
    } catch (e) {
      statusEl.textContent = e.message || "Sandbox unavailable";
    }
  }
  document.getElementById("sbStartR1").onclick = () => startRole("r1");
  document.getElementById("sbStartLead").onclick = () => startRole("lead");
  resetBtn.onclick = async () => {
    if (!sid || !tokens) return;
    statusEl.textContent = "Resetting your sandbox…";
    const res = await origFetch("/sandbox/reset", {
      method: "POST",
      headers: {"X-Sandbox-Session": sid, "Authorization": "Bearer " + tokens.lead},
      cache: "no-store"
    });
    if (res.ok) {
      drafts = {};
      await refresh();
      statusEl.textContent = `Sandbox reset · 5 fictional cases restored`;
    } else {
      statusEl.textContent = "Reset failed — start a new session";
    }
  };
})();
</script>
"""


def create_sandbox_app(
    html_provider: Callable[[], str],
    root_dir: Path,
    max_sessions: int = 64,
    ttl_seconds: int = 1800,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> Starlette:
    """Create the isolated multi-visitor fictional Starlette sandbox app."""
    manager = SandboxManager(root_dir, max_sessions=max_sessions, ttl_seconds=ttl_seconds, clock=clock)

    def health(_request: Request):
        return JSONResponse(
            {
                "status": "ok",
                "mode": "fictional-sandbox",
                "service": "payment-review",
                "isolation": "per-visitor-sqlite",
            },
            headers={"Cache-Control": "no-store"},
        )

    def api_docs(_request: Request):
        html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sandbox API Reference · CombatFinRiskAfrica</title>
<style>
body{margin:0;font:15px/1.55 "Segoe UI",Arial,sans-serif;color:#152e28;background:#f6f4ed}
header{background:#073e32;color:white;padding:18px 5%;border-bottom:3px solid #bc8848}
main{max-width:960px;margin:24px auto;padding:0 5%}
table{width:100%;border-collapse:collapse;background:white;border:1px solid #d8dfdd;margin:16px 0}
th,td{padding:10px 12px;border-bottom:1px solid #d8dfdd;text-align:left;vertical-align:top}
th{background:#e8f4ec}code{background:#eef2f0;padding:1px 5px;border-radius:4px;font-size:13px}
.note{background:#e8f4ec;border-left:4px solid #006447;padding:12px 16px;margin:16px 0}
</style></head><body>
<header><strong>CombatFinRiskAfrica</strong> · Isolated Fictional Sandbox API</header>
<main>
<h1>Endpoints and per-visitor isolation</h1>
<div class="note">Fictional demo only. Every visitor receives a private temporary SQLite database (auto-expires after 30 minutes idle). No real payments, personal data, private research files, or paid AI calls exist in this service.</div>
<table>
<thead><tr><th>Method &amp; path</th><th>Auth</th><th>Purpose</th></tr></thead>
<tbody>
<tr><td><code>GET /</code></td><td>Public</td><td>Interactive Phase 4 workspace with one-click live sandbox bar.</td></tr>
<tr><td><code>GET /health</code></td><td>Public</td><td>Health check and isolation mode.</td></tr>
<tr><td><code>GET /docs</code></td><td>Public</td><td>This static API reference.</td></tr>
<tr><td><code>POST /sandbox/session</code></td><td>Public</td><td>Creates an isolated SQLite session seeded with 5 fictional cases and returns ephemeral role tokens.</td></tr>
<tr><td><code>POST /sandbox/reset</code></td><td><code>X-Sandbox-Session</code> + <code>r1</code>/<code>lead</code></td><td>Resets only your own sandbox back to the 5 fictional cases.</td></tr>
<tr><td><code>GET /queue</code></td><td><code>X-Sandbox-Session</code> + Bearer</td><td>Lists your session's open cases ordered by deadline.</td></tr>
<tr><td><code>POST /score</code></td><td><code>X-Sandbox-Session</code> + <code>ingress</code></td><td>Scores a synthetic payment idempotently.</td></tr>
<tr><td><code>GET /case/{cid}/status</code></td><td><code>X-Sandbox-Session</code> + owner/lead</td><td>Reads case evidence, history, revision, and events.</td></tr>
<tr><td><code>GET /case/{cid}/replay</code></td><td><code>X-Sandbox-Session</code> + owner/lead</td><td>Replays frozen rules at original threshold and 81.</td></tr>
<tr><td><code>GET /case/{cid}/brief</code></td><td><code>X-Sandbox-Session</code> + owner/lead</td><td>Read-only draft brief. Sends nothing.</td></tr>
<tr><td><code>POST /case/{cid}/action</code></td><td><code>X-Sandbox-Session</code> + role</td><td>Applies claim/release/refer/close/takeover with revision check.</td></tr>
<tr><td><code>GET /action/{action_id}/receipt</code></td><td><code>X-Sandbox-Session</code> + role</td><td>Confirms whether an action was recorded.</td></tr>
</tbody>
</table>
</main></body></html>"""
        return HTMLResponse(
            html,
            headers={
                "Cache-Control": "no-store",
                "Content-Security-Policy": (
                    "default-src 'none'; style-src 'unsafe-inline'; "
                    "frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
                ),
            },
        )

    def create_session(_request: Request):
        payload = manager.create_session()
        return JSONResponse(payload, headers={"Cache-Control": "no-store"})

    def reset_session(request: Request):
        sid = request.headers.get(SESSION_HEADER, "")
        auth = request.headers.get("authorization", "")
        result = manager.reset_session(sid, auth)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})

    async def sandbox_endpoint(request: Request):
        sid = request.headers.get(SESSION_HEADER, "")
        auth = request.headers.get("authorization", "")
        service, actor = manager.resolve(sid, auth)
        scoring = request.method == "POST" and "cid" not in request.path_params
        if (actor == "ingress") != scoring:
            raise HTTPException(403)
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
                    result = await run_in_threadpool(
                        service.score, key, Payment.model_validate_json(data)
                    )
            elif cid:
                result = await run_in_threadpool(
                    service.case,
                    cid,
                    actor,
                    replay=request.url.path.endswith(("/replay", "/brief")),
                )
                if request.url.path.endswith("/brief"):
                    result = case_brief(result)
            elif action_id is not None:
                result = await run_in_threadpool(service.action_receipt, action_id, actor)
            else:
                result = await run_in_threadpool(service.queue, actor)
                result["viewer"] = actor
        except ValidationError:
            raise HTTPException(422) from None
        payload = result if action_id is not None else {"demo": True, **result}
        return JSONResponse(payload, headers={"Cache-Control": "no-store"})

    def dashboard(_request: Request):
        html = (
            html_provider()
            .replace('data-service="offline"', 'data-service="local"', 1)
            .replace("connect-src 'none'", "connect-src 'self'", 1)
            .replace("</header>", "</header>" + SANDBOX_CLIENT_BAR, 1)
        )
        return HTMLResponse(
            html,
            headers={
                "Cache-Control": "no-store",
                "Content-Security-Policy": (
                    "default-src 'none'; img-src data:; script-src 'unsafe-inline'; "
                    "style-src 'unsafe-inline'; connect-src 'self'; "
                    "frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
                ),
            },
        )

    return Starlette(
        routes=[
            Route("/", dashboard),
            Route("/health", health),
            Route("/docs", api_docs),
            Route("/sandbox/session", create_session, methods=["POST"]),
            Route("/sandbox/reset", reset_session, methods=["POST"]),
            Route("/score", sandbox_endpoint, methods=["POST"]),
            Route("/queue", sandbox_endpoint),
            Route("/case/{cid}/status", sandbox_endpoint),
            Route("/case/{cid}/replay", sandbox_endpoint),
            Route("/case/{cid}/brief", sandbox_endpoint),
            Route("/case/{cid}/action", sandbox_endpoint, methods=["POST"]),
            Route("/action/{action_id}/receipt", sandbox_endpoint),
        ]
    )
