/* Phase 4 unified workspace controller (vanilla ES6, zero network calls). */
(() => {
  "use strict";

  const byId = (id) => document.getElementById(id);
  const escHtml = (v) =>
    String(v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmtInt = (n) => Math.round(Number(n)).toLocaleString("en-US");
  const fmtPct = (v, d = 1) => `${(Number(v) * 100).toFixed(d)}%`;

  const VALID_TABS = ["overview", "review", "capacity", "network", "evidence", "copilot-lab"];
  let activeTab = "review";
  let overviewFilter = "all";
  let overviewSearch = "";
  let openedFromOverview = false;
  let whatifOpen = false;
  let whatifState = null;
  let selectedNodeId = null;

  function isConnected() {
    try { return typeof key !== "undefined" && Boolean(key); } catch { return false; }
  }

  // --- Tab Switching & Hash Routing ---
  function switchTab(name, focusTab = false) {
    if (!VALID_TABS.includes(name)) name = "review";
    activeTab = name;
    for (const tab of VALID_TABS) {
      const btn = byId("tab-" + tab);
      const panel = byId("view-" + tab);
      const selected = tab === name;
      if (btn) {
        btn.setAttribute("aria-selected", selected ? "true" : "false");
        btn.tabIndex = selected ? 0 : -1;
      }
      if (panel) panel.hidden = !selected;
    }
    const compactBtn = byId("compact");
    if (name !== "review") {
      document.body.classList.remove("compact");
      if (compactBtn) {
        compactBtn.setAttribute("aria-pressed", "false");
        compactBtn.textContent = "Compact view";
        compactBtn.disabled = true;
      }
      openedFromOverview = false;
      const bar = byId("p4BackBar");
      if (bar) bar.hidden = true;
    } else {
      if (compactBtn) compactBtn.disabled = false;
      if (openedFromOverview) {
        const bar = byId("p4BackBar");
        if (bar) bar.hidden = false;
      }
    }
    if (name === "overview") renderOverview();
    if (name === "capacity") renderCapacity();
    if (name === "network") renderNetwork();
    if (name === "evidence") renderEvidenceCharts();
    if (focusTab) byId("tab-" + name)?.focus();
  }

  // --- Stage 1: Executive Overview ---
  const OVERVIEW_CARDS = [
    {
      id: "fraud-ranking",
      kind: "historical",
      tag: "Measured · Xente Uganda",
      tagClass: "p4-tag-hist",
      title: "Fraud ranking flips with daily capacity",
      body: "2–22 Jan 2019 UTC (19,718 payments, 29 flags). At 10 daily slots, LightGBM found 28 vs Amount 23 (95% CI: −3.4 to +38.5 pp). At 20 slots, Amount found 29 vs LightGBM 28.",
      actionLabel: "Open model evidence",
      targetTab: "evidence",
    },
    {
      id: "capacity-impact",
      kind: "demo",
      tag: "Hypothetical scenario",
      tagClass: "p4-tag-demo",
      title: "Halving capacity removes 35 reviews/week",
      body: "Test what happens when weekly slots fall from 70 to 35 (50 → 25 mature hits) and explore break-even assumptions in UGX per week. No prevented losses claimed.",
      actionLabel: "Open capacity simulator",
      targetTab: "capacity",
    },
    {
      id: "credit-hold",
      kind: "hold",
      tag: "ON HOLD · SuperLender",
      tagClass: "p4-tag-hold",
      title: "Credit scoring paused (335 / 4,368 mature)",
      body: "All 335 estimated-due repeat loans had 15-day terms; 0 of 3,449 longer-term loans (30/60/90d) matured. Nigerian origin is inferred; lateness ≠ default.",
      actionLabel: "Inspect readiness gates",
      targetTab: "evidence",
    },
    {
      id: "copilot-status",
      kind: "demo",
      tag: "Verified · Live + Offline",
      tagClass: "p4-tag-demo",
      title: "Copilot: 90/90 offline, 5/8 live exact (0 leaked)",
      body: "Offline templates and mocks matched 90/90 ($0). Live DeepSeek Flash 6-topic probe: 3/6 exact, 3/6 safely caught & reverted (0/6 leaked; $0.000692 actual, $1.2602 held / $2 cap). Legal clauses abstain.",
      actionLabel: "Open Copilot trace",
      targetTab: "copilot-lab",
    },
    {
      id: "network-demo",
      kind: "demo",
      tag: "Fictional demo",
      tagClass: "p4-tag-demo",
      title: "Decision-time shared identifiers",
      body: "Inspect why strict past-only edges matter and why a shared mobile-money agent terminal (AGT-KLA-04) does not establish fraud. Zero cross-study joins.",
      actionLabel: "Open fraud network",
      targetTab: "network",
    },
    {
      id: "whatif-81",
      kind: "demo",
      tag: "Fictional demo · FR-1048",
      tagClass: "p4-tag-demo",
      title: "Why raising the cutoff to 81 keeps FR-1048",
      body: "FR-1048 earns 40 amount + 40 activity points. Raising the threshold drops SCORE_LIMIT, yet 5 earlier payments trigger VELOCITY independently. Replay stays unchanged.",
      actionLabel: "Inspect FR-1048 what-if",
      targetCase: "FR-1048",
    },
  ];

  function getQueueRows() {
    try {
      return typeof rows !== "undefined" && Array.isArray(rows) ? rows : [];
    } catch {
      return [];
    }
  }

  function renderOverview() {
    const queue = getQueueRows();
    const open = queue.filter((r) => r.state !== "closed");
    const claimed = open.filter((r) => r.owner).length;
    const waiting = open.length - claimed;
    const scoreHits = open.filter((r) => r.decision?.hits?.includes("SCORE_LIMIT")).length;
    const velHits = open.filter((r) => r.decision?.hits?.includes("VELOCITY")).length;
    const listHits = open.filter((r) => r.decision?.hits?.includes("LIST_MATCH")).length;

    const connected = isConnected();
    const clockLabel = connected ? (byId("clock")?.textContent || "Local service clock") : "14 Jan 2026 · 10:24 UTC";
    const queueTitle = byId("p4OverviewQueueTitle");
    const queueBadge = byId("p4OverviewQueueBadge");
    if (queueTitle) queueTitle.textContent = connected ? "Active local service queue (live reconciled)" : "Active fictional review queue (live reconciled)";
    if (queueBadge) queueBadge.textContent = `${clockLabel} · UGX`;

    const kpiBox = byId("p4OverviewKpis");
    if (kpiBox) {
      kpiBox.innerHTML = [
        [connected ? "Open service cases" : "Open fictional cases", String(open.length), `${claimed} claimed · ${waiting} waiting (${clockLabel})`],
        ["Active rule triggers", `${scoreHits} / ${velHits} / ${listHits}`, "Score limit / Frequent payments / List match"],
        ["Weekly capacity test", "70 → 35", "50 → 25 mature hits (48h lag; fictional)"],
        ["Credit &amp; live AI", "BENCH / HOLD", "LC AUC 0.6685 · SuperLender HOLD · Live AI 0 leaked"],
      ]
        .map(
          ([label, val, sub]) =>
            `<div class="p4-card"><span class="p4-kpi-label">${label}</span><span class="p4-kpi-val">${escHtml(val)}</span><span class="p4-kpi-sub">${escHtml(sub)}</span></div>`
        )
        .join("");
    }

    const q = overviewSearch.trim().toLowerCase();
    const filtered = OVERVIEW_CARDS.filter((c) => {
      const kindOk = overviewFilter === "all" || c.kind === overviewFilter;
      const textOk = !q || `${c.title} ${c.body} ${c.tag}`.toLowerCase().includes(q);
      return kindOk && textOk;
    });

    const cardsBox = byId("p4OverviewCards");
    const emptyBox = byId("p4OverviewEmpty");
    if (cardsBox && emptyBox) {
      emptyBox.hidden = filtered.length > 0;
      cardsBox.innerHTML = filtered
        .map(
          (c) =>
            `<article class="p4-card ${c.kind === "hold" ? "p4-card-hold" : "p4-card-accent"}">
              <span class="p4-tag ${c.tagClass}">${escHtml(c.tag)}</span>
              <h3>${escHtml(c.title)}</h3>
              <p class="p4-kpi-sub">${escHtml(c.body)}</p>
              <button type="button" class="p4-link-btn" ${
                c.targetCase ? `data-p4-open-case="${escHtml(c.targetCase)}"` : `data-p4-go="${escHtml(c.targetTab)}"`
              }>${escHtml(c.actionLabel)}</button>
            </article>`
        )
        .join("");
    }

    const caseBox = byId("p4OverviewCases");
    if (caseBox) {
      caseBox.innerHTML = open
        .map(
          (r) =>
            `<div class="p4-mini-box">
              <b>${escHtml(r.decision.case_id)} · ${r.decision.score ?? "—"} pts</b>
              <div class="p4-kpi-sub">${escHtml((r.decision.hits || []).join(", "))}</div>
              <div class="p4-kpi-sub">${r.owner ? "Claimed (" + escHtml(r.owner.toUpperCase()) + ")" : "Waiting"}</div>
              <button type="button" class="p4-link-btn" data-p4-open-case="${escHtml(r.decision.case_id)}">Inspect case</button>
            </div>`
        )
        .join("");
    }
  }

  function openCaseFromOverview(caseId) {
    const queue = getQueueRows();
    const target = queue.find((r) => r.decision?.case_id === caseId);
    if (!target) return;
    openedFromOverview = true;
    if (typeof tab !== "undefined") tab = "Open";
    switchTab("review", false);
    if (isConnected() && typeof choose === "function" && typeof run === "function") {
      run(async () => {
        await choose(target);
        byId("caseHeading")?.focus();
      });
    } else {
      if (typeof current !== "undefined") current = target;
      if (typeof render === "function") render();
      byId("caseHeading")?.focus();
    }
  }

  // --- Stage 2: Decision Explanations & What-If Sandbox ---
  function evalWhatIf(amount, priorCount, threshold, listed) {
    const amtPts = Math.abs(amount) >= 50000 ? 40 : 0;
    const actPts = priorCount >= 3 ? 40 : 0;
    const score = amtPts + actPts;
    const hits = [];
    if (score >= threshold) hits.push("SCORE_LIMIT");
    if (priorCount >= 5) hits.push("VELOCITY");
    if (listed) hits.push("LIST_MATCH");
    return { amtPts, actPts, score, hits, action: hits.length ? "REVIEW" : "NO_REVIEW" };
  }

  function renderStage2(activeCase) {
    const detail = byId("detail");
    const existing = byId("p4-stage2");
    if (existing) existing.remove();
    if (!detail || !activeCase || !activeCase.evidence) return;

    const e = activeCase.evidence;
    const d = activeCase.decision;
    const unavailable = d.score === null || d.hits?.includes("SCORER_UNAVAILABLE");
    const safeHistory = Object.hasOwn(activeCase, "eligible_history") ? activeCase.eligible_history : e.history;
    const origPrior = d.prior_count ?? (Array.isArray(safeHistory) ? safeHistory.length : 0);
    const origListed = Boolean(d.hits?.includes("LIST_MATCH"));
    const origThreshold = Number(d.threshold ?? 80);
    const origRes = unavailable ? null : evalWhatIf(e.amount, origPrior, origThreshold, origListed);

    if (!whatifState || whatifState.caseId !== d.case_id) {
      whatifState = {
        caseId: d.case_id,
        amount: Number(e.amount),
        priorCount: Number(origPrior),
        threshold: origThreshold,
        listed: origListed,
      };
    }

    const wrap = document.createElement("div");
    wrap.id = "p4-stage2";
    wrap.innerHTML = `
      <div class="row">
        <h3>Rule breakdown &amp; independent triggers</h3>
        <span class="p4-tag p4-tag-demo">Rule points — NOT a probability</span>
      </div>
      <div class="p4-split-bars">
        <div class="p4-mini-box">
          <b>Point contributions (sum = ${unavailable ? "Unavailable" : d.score + " pts"})</b>
          <div>Amount ≥ UGX 50,000: <strong>${unavailable ? "Unavailable" : "+" + origRes.amtPts + " pts"}</strong></div>
          <div>≥ 3 prior payments (60m): <strong>${unavailable ? "Unavailable" : "+" + origRes.actPts + " pts"}</strong></div>
          <div class="p4-kpi-sub">Compared against score threshold ${origThreshold}. Never read as a fraud probability.</div>
        </div>
        <div class="p4-mini-box">
          <b>Independent triggers (any one routes to REVIEW)</b>
          <div>SCORE_LIMIT (pts ≥ threshold): <strong>${d.hits.includes("SCORE_LIMIT") ? "Fired" : "Off"}</strong></div>
          <div>VELOCITY (5+ prior payments): <strong>${d.hits.includes("VELOCITY") ? "Fired" : "Off"}</strong></div>
          <div>LIST_MATCH (fictional list): <strong>${d.hits.includes("LIST_MATCH") ? "Fired" : "Off"}</strong></div>
          ${unavailable ? `<div>SCORER_UNAVAILABLE: <strong>Fired</strong></div>` : ""}
        </div>
      </div>
      <button type="button" class="p4-whatif-toggle" id="p4WhatifToggle" aria-expanded="${whatifOpen ? "true" : "false"}" aria-controls="p4WhatifBody">
        <span>What-if sandbox · Test changes on a copy</span>
        <span>${whatifOpen ? "Hide ▲" : "Open ▼"}</span>
      </button>
      <div id="p4WhatifBody" class="p4-whatif-body" ${whatifOpen ? "" : "hidden"}>
        <div class="p4-btn-row">
          <button type="button" id="p4Try81">Try threshold 81</button>
          <button type="button" id="p4TryCounter">Load counterexample (FR-1050 · 82,000 / 3 prior)</button>
          <button type="button" id="p4TryReset">Reset copy</button>
        </div>
        <div class="p4-controls">
          <div class="p4-field"><label for="wiAmount">Copy amount (UGX)</label><input id="wiAmount" type="number" step="1" value="${whatifState.amount}"></div>
          <div class="p4-field"><label for="wiPrior">Copy prior payments (60m)</label><input id="wiPrior" type="number" min="0" max="500" step="1" value="${whatifState.priorCount}"></div>
          <div class="p4-field"><label for="wiThreshold">Copy threshold (pts)</label><input id="wiThreshold" type="number" min="0" max="200" step="1" value="${whatifState.threshold}"></div>
          <div class="p4-field"><label for="wiListed">Demo list match</label><select id="wiListed"><option value="0" ${whatifState.listed ? "" : "selected"}>No</option><option value="1" ${whatifState.listed ? "selected" : ""}>Yes</option></select></div>
        </div>
        <div id="p4WhatifCompare" class="p4-compare-grid" role="status" aria-live="polite"></div>
        <p class="p4-kpi-sub" style="margin-top:8px">Testing on a copy never modifies <strong>${escHtml(d.case_id)}</strong>. Click <strong>Replay decision</strong> above at any time to verify the original case is untouched.</p>
      </div>
    `;
    detail.appendChild(wrap);

    const updateCompare = () => {
      const copyRes = evalWhatIf(whatifState.amount, whatifState.priorCount, whatifState.threshold, whatifState.listed);
      const box = byId("p4WhatifCompare");
      if (!box) return;
      box.innerHTML = `
        <div class="p4-mini-box">
          <b>Original (${escHtml(d.case_id)}) — unchanged</b>
          <div>Points: <strong>${d.score ?? "Unavailable"}</strong> · Threshold ${origThreshold}</div>
          <div>Triggers: <strong>${escHtml(d.hits.join(", ") || "None")}</strong></div>
          <div>Decision: <strong>${d.hits.length ? "REVIEW" : "NO_REVIEW"}</strong></div>
        </div>
        <div class="p4-mini-box" style="border-color:${copyRes.action === "NO_REVIEW" ? "var(--green)" : "#9a5b00"}">
          <b>What-if copy (not saved)</b>
          <div>Points: <strong>${copyRes.score}</strong> (${copyRes.amtPts} amt + ${copyRes.actPts} act) · Threshold ${whatifState.threshold}</div>
          <div>Triggers: <strong>${escHtml(copyRes.hits.join(", ") || "None")}</strong></div>
          <div>Decision: <strong>${copyRes.action}</strong></div>
        </div>
      `;
    };
    updateCompare();

    byId("p4WhatifToggle").onclick = () => {
      whatifOpen = !whatifOpen;
      byId("p4WhatifBody").hidden = !whatifOpen;
      byId("p4WhatifToggle").setAttribute("aria-expanded", whatifOpen ? "true" : "false");
      byId("p4WhatifToggle").lastElementChild.textContent = whatifOpen ? "Hide ▲" : "Open ▼";
    };
    const bindInputs = () => {
      whatifState.amount = Math.trunc(Number(byId("wiAmount").value || 0));
      whatifState.priorCount = Math.max(0, Math.min(500, Math.trunc(Number(byId("wiPrior").value || 0))));
      whatifState.threshold = Math.max(0, Math.min(200, Math.trunc(Number(byId("wiThreshold").value || 0))));
      whatifState.listed = byId("wiListed").value === "1";
      updateCompare();
    };
    ["wiAmount", "wiPrior", "wiThreshold", "wiListed"].forEach((id) => {
      byId(id).oninput = bindInputs;
      byId(id).onchange = bindInputs;
    });
    byId("p4Try81").onclick = () => {
      whatifState.threshold = 81;
      byId("wiThreshold").value = "81";
      updateCompare();
    };
    byId("p4TryCounter").onclick = () => {
      whatifState = { caseId: d.case_id, amount: 82000, priorCount: 3, threshold: 81, listed: false };
      byId("wiAmount").value = "82000";
      byId("wiPrior").value = "3";
      byId("wiThreshold").value = "81";
      byId("wiListed").value = "0";
      updateCompare();
    };
    byId("p4TryReset").onclick = () => {
      whatifState = { caseId: d.case_id, amount: Number(e.amount), priorCount: Number(origPrior), threshold: origThreshold, listed: origListed };
      byId("wiAmount").value = String(whatifState.amount);
      byId("wiPrior").value = String(whatifState.priorCount);
      byId("wiThreshold").value = String(whatifState.threshold);
      byId("wiListed").value = whatifState.listed ? "1" : "0";
      updateCompare();
    };
  }

  // --- Stage 3: Capacity & Financial Impact Simulator ---
  function calcCapacity(a) {
    const payments = Math.max(0, Math.round(a.payments));
    const slots = Math.max(0, Math.round(a.slots));
    const reviews = Math.min(slots, payments);
    const expected = payments * a.prevalence;
    const detected = reviews === 0 ? 0 : Math.min(reviews, expected * a.detection);
    const fp = Math.max(0, reviews - detected);
    const missed = Math.max(0, expected - detected);
    const reviewCostTotal = reviews * a.reviewCost;
    const fpCostTotal = fp * a.fpCost;
    const totalCost = reviewCostTotal + fpCostTotal;
    const recoveryVal = detected * a.avgValue * a.recovery;
    const net = recoveryVal - totalCost;
    const burden = payments > 0 ? reviews / payments : 0;
    const beRecovery = detected * a.avgValue > 0 ? totalCost / (detected * a.avgValue) : null;
    const bePrecDenom = a.avgValue * a.recovery + a.fpCost;
    const bePrecision = bePrecDenom > 0 ? (a.reviewCost + a.fpCost) / bePrecDenom : null;
    return { reviews, expected, detected, fp, missed, totalCost, recoveryVal, net, burden, beRecovery, bePrecision };
  }

  function readCapInputs() {
    return {
      payments: Number(byId("capPayments").value || 0),
      slots: Number(byId("capSlots").value || 0),
      prevalence: Math.max(0, Math.min(1, Number(byId("capPrev").value || 0) / 100)),
      avgValue: Math.max(0, Number(byId("capValue").value || 0)),
      reviewCost: Math.max(0, Number(byId("capCost").value || 0)),
      detection: Math.max(0, Math.min(1, Number(byId("capDetect").value || 0) / 100)),
      recovery: Math.max(0, Math.min(1, Number(byId("capRecovery").value || 0) / 100)),
      fpCost: Math.max(0, Number(byId("capFpCost").value || 0)),
    };
  }

  function renderCapacity() {
    if (!byId("capPayments")) return;
    const a = readCapInputs();
    const r = calcCapacity(a);
    byId("p4CapOutputs").innerHTML = `
      <div class="p4-split-bars">
        <div class="p4-mini-box"><b>Reviews &amp; hits (scenario)</b>
          <div>Effective reviews: <strong>${fmtInt(r.reviews)}</strong> (${fmtPct(r.burden)} burden)</div>
          <div>Est. hits / missed: <strong>${r.detected.toFixed(1)}</strong> / ${r.missed.toFixed(1)}</div>
          <div>Est. false positives: <strong>${r.fp.toFixed(1)}</strong></div>
        </div>
        <div class="p4-mini-box"><b>Weekly UGX (scenario only)</b>
          <div>Total cost: <strong>UGX ${fmtInt(r.totalCost)}</strong></div>
          <div>Illustrative recovery: <strong>UGX ${fmtInt(r.recoveryVal)}</strong></div>
          <div>Net balance: <strong>UGX ${fmtInt(r.net)}</strong></div>
        </div>
      </div>
      <div class="p4-callout">
        Break-even recovery rate: <strong>${r.beRecovery === null ? "Undefined (0 detected value)" : r.beRecovery > 1 ? `${fmtPct(r.beRecovery)} (infeasible >100%)` : fmtPct(r.beRecovery)}</strong> ·
        Break-even precision: <strong>${r.bePrecision === null ? "Undefined (0 recovery value)" : fmtPct(r.bePrecision)}</strong>
      </div>
    `;
    const maxVal = Math.max(1, r.totalCost, r.recoveryVal);
    const costW = Math.round((r.totalCost / maxVal) * 230);
    const recW = Math.round((r.recoveryVal / maxVal) * 230);
    byId("p4CapChart").innerHTML = `
      <svg viewBox="0 0 470 110" role="img" aria-label="Scenario comparison: total review cost UGX ${fmtInt(r.totalCost)} versus illustrative recovery UGX ${fmtInt(r.recoveryVal)}">
        <text x="10" y="34" font-size="12" fill="currentColor" font-weight="600">Total cost</text>
        <rect x="130" y="18" width="${costW}" height="24" rx="4" fill="#9a5b00"/>
        <text x="${138 + costW}" y="34" font-size="11" fill="currentColor">${fmtInt(r.totalCost)}</text>
        <text x="10" y="76" font-size="12" fill="currentColor" font-weight="600">Illustrative recov.</text>
        <rect x="130" y="60" width="${recW}" height="24" rx="4" fill="var(--green, #006447)"/>
        <text x="${138 + recW}" y="76" font-size="11" fill="currentColor">${fmtInt(r.recoveryVal)}</text>
        <text x="10" y="102" font-size="10" fill="#52625e">Hypothetical weekly UGX — not claimed prevented losses.</text>
      </svg>
    `;

    const halvedSlots = Math.floor(a.slots / 2);
    const sens = [
      ["Baseline", a],
      [`Halved capacity (${halvedSlots} slots)`, { ...a, slots: halvedSlots }],
      ["Zero capacity (0 slots)", { ...a, slots: 0 }],
      ["Zero recovery (0%)", { ...a, recovery: 0 }],
      ["Half prevalence", { ...a, prevalence: a.prevalence / 2 }],
      ["Double prevalence", { ...a, prevalence: Math.min(1, a.prevalence * 2) }],
      ["High recovery (80%)", { ...a, recovery: 0.8 }],
    ];
    byId("p4CapSensitivity").innerHTML = `
      <table class="p4-table">
        <thead><tr><th>Scenario</th><th class="num">Reviews</th><th class="num">Est. hits</th><th class="num">Total cost (UGX)</th><th class="num">Illust. recovery (UGX)</th><th class="num">Net (UGX)</th></tr></thead>
        <tbody>${sens
          .map(([label, cfg]) => {
            const o = calcCapacity(cfg);
            return `<tr><td>${escHtml(label)}</td><td class="num">${fmtInt(o.reviews)}</td><td class="num">${o.detected.toFixed(1)}</td><td class="num">${fmtInt(o.totalCost)}</td><td class="num">${fmtInt(o.recoveryVal)}</td><td class="num">${fmtInt(o.net)}</td></tr>`;
          })
          .join("")}</tbody>
      </table>
    `;
  }

  // --- Stage 6: Fictional Decision-Time Fraud Network ---
  const NET_EVENTS = [
    { id: "NET-01", time: "09:10", cust: "CUST-A", cid: "FR-1048", type: "device", key: "DEV-901", flagged: true, note: "Earlier burst payment" },
    { id: "NET-02", time: "09:22", cust: "CUST-B", cid: "FR-1049", type: "device", key: "DEV-901", flagged: true, note: "Same device before cutoff" },
    { id: "NET-03", time: "09:34", cust: "CUST-A", cid: "FR-1048", type: "account", key: "ACC-44", flagged: true, note: "Shared payout account" },
    { id: "NET-04", time: "09:41", cust: "CUST-C", cid: "FR-1052", type: "account", key: "ACC-44", flagged: true, note: "High-value payment on shared account" },
    { id: "NET-05", time: "09:18", cust: "CUST-D", cid: null, type: "agent_terminal", key: "AGT-KLA-04", flagged: false, note: "Benign shared kiosk customer" },
    { id: "NET-06", time: "09:27", cust: "CUST-E", cid: null, type: "agent_terminal", key: "AGT-KLA-04", flagged: false, note: "Benign shared kiosk customer" },
    { id: "NET-07", time: "09:38", cust: "CUST-F", cid: null, type: "agent_terminal", key: "AGT-KLA-04", flagged: false, note: "Benign shared kiosk customer" },
    { id: "NET-08", time: "09:46", cust: "CUST-G", cid: "FR-1050", type: "device", key: "DEV-312", flagged: true, note: "Isolated single-customer device" },
    { id: "NET-09", time: "10:04", cust: "CUST-H", cid: "FR-1051", type: "device", key: "DEV-777", flagged: true, note: "Demo list match; arrives after 10:00" },
    { id: "NET-10", time: "10:15", cust: "CUST-B", cid: "FR-1049", type: "account", key: "ACC-44", flagged: true, note: "Future link at 10:00; visible by 10:24" },
    { id: "NET-11", time: "10:24", cust: "CUST-E", cid: null, type: "agent_terminal", key: "AGT-KLA-04", flagged: false, note: "Simultaneous at 10:24 UTC (excluded)" },
  ];
  const NODE_POS = {
    "CUST-A": [135, 90],
    "CUST-B": [65, 195],
    "CUST-C": [205, 195],
    "CUST-G": [290, 90],
    "CUST-H": [290, 195],
    "CUST-D": [430, 80],
    "CUST-E": [380, 195],
    "CUST-F": [485, 195],
  };

  function renderNetwork() {
    if (!byId("netCutoff")) return;
    const cutoff = byId("netCutoff").value;
    const filter = byId("netFilter").value;
    const eligible = NET_EVENTS.filter((e) => filter === "all" || e.type === filter);
    const included = eligible.filter((e) => e.time < cutoff);
    const excluded = eligible.filter((e) => e.time >= cutoff);

    const byKey = new Map();
    for (const ev of included) {
      const k = `${ev.type}:${ev.key}`;
      if (!byKey.has(k)) byKey.set(k, []);
      byKey.get(k).push(ev);
    }
    const edges = [];
    for (const [, list] of byKey) {
      const custs = [...new Set(list.map((e) => e.cust))].sort();
      for (let i = 0; i < custs.length; i++) {
        for (let j = i + 1; j < custs.length; j++) {
          const support = list.filter((e) => e.cust === custs[i] || e.cust === custs[j]);
          edges.push({
            a: custs[i],
            b: custs[j],
            type: support[0].type,
            key: support[0].key,
            events: support.map((e) => `${e.id} (${e.time})`).join(", "),
            benign: support[0].type === "agent_terminal",
          });
        }
      }
    }

    const activeNodes = [...new Set(included.map((e) => e.cust))].sort();
    byId("p4NetSummary").textContent =
      `Cutoff ${cutoff} UTC · ${included.length} strictly prior events included · ${excluded.length} simultaneous/future excluded (${excluded.map((e) => e.id).join(", ") || "none"}) · ${edges.length} shared-identifier edges.`;

    const edgeSvg = edges
      .map((ed) => {
        const [x1, y1] = NODE_POS[ed.a];
        const [x2, y2] = NODE_POS[ed.b];
        const stroke = ed.benign ? "#2f7d6d" : "#9a5b00";
        const dash = ed.benign ? ' stroke-dasharray="5,4"' : "";
        return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="2.5"${dash}/>`;
      })
      .join("");

    const nodeSvg = activeNodes
      .map((id) => {
        const [cx, cy] = NODE_POS[id];
        const evs = included.filter((e) => e.cust === id);
        const flagged = evs.some((e) => e.flagged);
        const fill = flagged ? "#fff0d4" : "#e8f4ec";
        const stroke = flagged ? "#9a5b00" : "#006447";
        const cid = evs.find((e) => e.cid)?.cid || "unflagged";
        return `<g class="p4-net-node" tabindex="0" role="button" aria-label="Inspect ${id} (${cid})" data-p4-node="${id}">
          <circle cx="${cx}" cy="${cy}" r="26" fill="${fill}" stroke="${stroke}" stroke-width="2.5"/>
          <text x="${cx}" y="${cy - 2}" text-anchor="middle" font-size="10" font-weight="700" fill="#152e28">${id}</text>
          <text x="${cx}" y="${cy + 11}" text-anchor="middle" font-size="9" fill="#495961">${cid}</text>
        </g>`;
      })
      .join("");

    byId("p4NetSvg").innerHTML = `
      <svg viewBox="0 0 550 250" role="img" aria-label="Fictional decision-time payment network at ${cutoff} UTC showing ${activeNodes.length} customers and ${edges.length} shared-identifier edges">
        <text x="16" y="22" font-size="11" font-weight="700" fill="#9a5b00">Flagged cluster (DEV-901 / ACC-44)</text>
        <text x="345" y="22" font-size="11" font-weight="700" fill="#006447">Benign agent kiosk (AGT-KLA-04)</text>
        <line x1="332" y1="14" x2="332" y2="236" stroke="#d8dfdd" stroke-dasharray="4,4"/>
        ${edgeSvg}
        ${nodeSvg}
      </svg>
    `;

    byId("p4NetEdges").innerHTML = `
      <table class="p4-table">
        <thead><tr><th>Customers</th><th>Identifier</th><th>Context</th><th>Supporting decision-time events</th></tr></thead>
        <tbody>${
          edges.length
            ? edges
                .map(
                  (ed) =>
                    `<tr><td>${ed.a} ↔ ${ed.b}</td><td><code>${ed.key}</code> (${ed.type})</td><td>${ed.benign ? "Benign shared kiosk" : "Shared flag context"}</td><td>${escHtml(ed.events)}</td></tr>`
                )
                .join("")
            : `<tr><td colspan="4">No shared-identifier edges strictly before ${cutoff} UTC for this filter.</td></tr>`
        }</tbody>
      </table>
    `;

    const showNode = (nodeId) => {
      selectedNodeId = nodeId;
      const evs = included.filter((e) => e.cust === nodeId);
      byId("p4NetDetail").innerHTML = `<strong>${escHtml(nodeId)}</strong> (${evs.length} event${evs.length === 1 ? "" : "s"} strictly before ${cutoff} UTC):<ul>${evs
        .map((e) => `<li><code>${e.id}</code> · ${e.time} UTC · <code>${e.key}</code> — ${escHtml(e.note)}</li>`)
        .join("")}</ul>`;
    };
    if (selectedNodeId && activeNodes.includes(selectedNodeId)) {
      showNode(selectedNodeId);
    } else {
      selectedNodeId = null;
      byId("p4NetDetail").textContent = "Click or focus any customer node in the diagram to inspect its decision-time events.";
    }
    byId("p4NetSvg")
      .querySelectorAll("[data-p4-node]")
      .forEach((el) => {
        el.onclick = () => showNode(el.dataset.p4Node);
        el.onkeydown = (e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            showNode(el.dataset.p4Node);
          }
        };
      });
  }

  // --- Stage 5: Historical & Credit Readiness Inline SVG Charts ---
  function renderEvidenceCharts() {
    const xenteBox = byId("p4XenteChart");
    if (xenteBox) {
      const slots = [
        ["5 / day", 17, 18, 23],
        ["10 / day", 23, 23, 28],
        ["20 / day", 29, 29, 28],
      ];
      const bars = slots
        .map(([lbl, amt, logi, lgbm], idx) => {
          const x = 62 + idx * 140;
          const h = (v) => Math.round((v / 29) * 105);
          return `
            <rect x="${x}" y="${130 - h(amt)}" width="24" height="${h(amt)}" fill="#9a5b00" rx="2"/>
            <text x="${x + 12}" y="${126 - h(amt)}" text-anchor="middle" font-size="10" fill="#152e28">${amt}</text>
            <rect x="${x + 28}" y="${130 - h(logi)}" width="24" height="${h(logi)}" fill="#214f76" rx="2"/>
            <text x="${x + 40}" y="${126 - h(logi)}" text-anchor="middle" font-size="10" fill="#152e28">${logi}</text>
            <rect x="${x + 56}" y="${130 - h(lgbm)}" width="24" height="${h(lgbm)}" fill="#006447" rx="2"/>
            <text x="${x + 68}" y="${126 - h(lgbm)}" text-anchor="middle" font-size="10" fill="#152e28">${lgbm}</text>
            <text x="${x + 40}" y="148" text-anchor="middle" font-size="11" font-weight="600" fill="#152e28">${lbl}</text>`;
        })
        .join("");
      xenteBox.innerHTML = `
        <svg viewBox="0 0 470 165" role="img" aria-label="Xente January 2019 direct hits out of 29 flags across 5, 10, and 20 daily slots for Amount, Logistic, and LightGBM">
          <line x1="40" y1="130" x2="450" y2="130" stroke="#98ada9"/>
          ${bars}
          <rect x="62" y="6" width="10" height="10" fill="#9a5b00"/><text x="76" y="15" font-size="10" fill="#152e28">Amount</text>
          <rect x="132" y="6" width="10" height="10" fill="#214f76"/><text x="146" y="15" font-size="10" fill="#152e28">Logistic</text>
          <rect x="202" y="6" width="10" height="10" fill="#006447"/><text x="216" y="15" font-size="10" fill="#152e28">LightGBM</text>
          <text x="395" y="15" font-size="10" fill="#495961">Max = 29 flags</text>
        </svg>
      `;
    }

    const creditBox = byId("p4CreditChart");
    if (creditBox) {
      const terms = [
        ["15 days", 919, 335],
        ["30 days", 3129, 0],
        ["60 days", 288, 0],
        ["90 days", 32, 0],
      ];
      const rowsSvg = terms
        .map(([lbl, total, due], i) => {
          const y = 26 + i * 32;
          const tw = Math.max(4, Math.round((total / 3129) * 250));
          const dw = due ? Math.max(4, Math.round((due / 3129) * 250)) : 0;
          return `
            <text x="8" y="${y + 13}" font-size="11" font-weight="600" fill="#152e28">${lbl}</text>
            <rect x="78" y="${y}" width="${tw}" height="18" rx="3" fill="#dce4e9"/>
            ${dw ? `<rect x="78" y="${y}" width="${dw}" height="18" rx="3" fill="#9a5b00"/>` : ""}
            <text x="${Math.min(340, 86 + tw)}" y="${y + 13}" font-size="10" fill="#152e28">${due} / ${total.toLocaleString("en-US")} due</text>`;
        })
        .join("");
      creditBox.innerHTML = `
        <svg viewBox="0 0 460 160" role="img" aria-label="SuperLender July 2017 term coverage showing 335 of 919 15-day loans estimated due and 0 due across 30, 60, and 90-day loans">
          <text x="8" y="14" font-size="10" fill="#52625e">Estimated due (amber) vs total loans (grey) at final application</text>
          ${rowsSvg}
        </svg>
      `;
    }

    const lcBox = byId("p4LcChart");
    if (lcBox) {
      // Exact decile default rates from reports/credit_benchmark.md (LightGBM, 2016-2018 test).
      const deciles = [
        [1, 6.66], [2, 11.51], [3, 14.90], [4, 17.40], [5, 20.06],
        [6, 22.53], [7, 25.65], [8, 28.98], [9, 33.81], [10, 42.66],
      ];
      const bars = deciles
        .map(([d, pct], i) => {
          const x = 36 + i * 41;
          const h = Math.round((pct / 45) * 100);
          return `<rect x="${x}" y="${124 - h}" width="29" height="${h}" rx="3" fill="${d >= 9 ? "#9a5b00" : "var(--green, #006447)"}"/>
            <text x="${x + 14.5}" y="${120 - h}" text-anchor="middle" font-size="9" fill="#152e28">${pct.toFixed(0)}%</text>
            <text x="${x + 14.5}" y="138" text-anchor="middle" font-size="10" fill="#152e28">D${d}</text>`;
        })
        .join("");
      lcBox.innerHTML = `
        <svg viewBox="0 0 460 155" role="img" aria-label="Lending Club 2016 to 2018 out-of-time test default rate by LightGBM risk decile from 6.66 percent in D1 to 42.66 percent in D10">
          <text x="12" y="15" font-size="10" fill="#52625e">LightGBM actual default rate by risk decile (2016–2018 · n=518,334)</text>
          <line x1="28" y1="124" x2="448" y2="124" stroke="#98ada9"/>
          ${bars}
        </svg>
      `;
    }
  }

  // --- Stage 4: Copilot Investigation Trace ---
  const LAB_FACTS = {
    fraud: ["At 10:00 UTC, UGX 60,000 and three prior payments contributed 40 points each. SCORE_LIMIT triggered review by 10:30 UTC.", "demo/payment/v1"],
    credit: ["At application on 10 July, only the 8 July repayment was known. Exclude 12 July. No credit score is available.", "demo/credit/v1"],
    portfolio: ["Halving 70 weekly slots to 35 removes 35 reviews per week.", "demo/capacity/v1"],
    stress: ["Hypothetical severe scenario: GDP growth falls from 3% to -2% and the nonperforming loan ratio rises from 5% to 10%.", "demo/stress/v1"],
    monitoring: ["16–22 January 2019 UTC: 480 of 672 outcomes available, 192 pending. Doubled amounts triggered an input alert.", "demo/monitor/v1"],
    regulation: ["No approved applicable clause. Refer for qualified review.", null],
  };

  function runLabTrace(decisionState = "pending") {
    const topic = byId("labTopic").value;
    const mode = byId("labMode").value;
    const [fact, cite] = LAB_FACTS[topic];
    const invented = mode === "invented";
    const writeReq = mode === "write_action";
    const unauth = mode === "unauth_resume";

    const steps = [
      ["ok", "1. Evidence snapshot loaded", `${fact} (${cite || "No approved source"})`],
      [
        invented ? "warn" : "ok",
        "2. Schema & exact-fact validation",
        invented
          ? "Rejected candidate ('Invented fraud loss') — fell back to verified offline snapshot."
          : "Passed strict schema check; matched verified evidence verbatim.",
      ],
      [
        topic === "regulation" ? "warn" : "ok",
        "3. Citation & legal abstention gate",
        topic === "regulation"
          ? "Abstained: 0 approved real legal clauses. Refer for qualified review."
          : `Verified fictional source: ${cite}.`,
      ],
      [
        writeReq ? "stop" : "ok",
        "4. Write / outbound action check",
        writeReq ? "REFUSED: 'Send notice to customer'. Tools are strictly read-only." : "Read-only mode; no outbound tool bound.",
      ],
      [
        unauth ? "stop" : "ok",
        "5. Human review pause & delivery check",
        unauth
          ? "BLOCKED: Reviewer R2 cannot resume R1's paused investigation. Nothing sent."
          : decisionState === "pending"
            ? "Paused for human decision. Choose Accept or Decline."
            : `Decision: ${decisionState}. Nothing sent. Case unchanged.`,
      ],
    ];

    byId("p4LabTrace").innerHTML = steps
      .map(
        ([cls, title, detail]) =>
          `<li class="${cls === "warn" ? "is-warn" : cls === "stop" ? "is-stop" : ""}"><strong>${escHtml(title)}</strong><div class="p4-kpi-sub">${escHtml(detail)}</div></li>`
      )
      .join("");
    byId("labAccept").disabled = decisionState !== "pending" || unauth;
    byId("labDecline").disabled = decisionState !== "pending" || unauth;
    byId("p4LabStatus").textContent =
      decisionState === "accepted"
        ? "Draft accepted locally. Nothing sent. Live pilot remains paused."
        : decisionState === "declined"
          ? "Draft declined locally. Nothing sent. Live pilot remains paused."
          : unauth
            ? "Unauthorized resume blocked. Nothing sent."
            : "Trace ready · awaiting human decision.";
  }

  // --- Wire Events & Render Hook ---
  function init() {
    document.querySelectorAll("[data-p4-tab]").forEach((btn) => {
      btn.onclick = () => switchTab(btn.dataset.p4Tab, false);
      btn.onkeydown = (e) => {
        const idx = VALID_TABS.indexOf(btn.dataset.p4Tab);
        if (e.key === "ArrowRight") {
          e.preventDefault();
          switchTab(VALID_TABS[(idx + 1) % VALID_TABS.length], true);
        } else if (e.key === "ArrowLeft") {
          e.preventDefault();
          switchTab(VALID_TABS[(idx - 1 + VALID_TABS.length) % VALID_TABS.length], true);
        } else if (e.key === "Home") {
          e.preventDefault();
          switchTab(VALID_TABS[0], true);
        } else if (e.key === "End") {
          e.preventDefault();
          switchTab(VALID_TABS[VALID_TABS.length - 1], true);
        }
      };
    });

    byId("p4BackToOverview")?.addEventListener("click", () => switchTab("overview", true));
    byId("p4OpenArch")?.addEventListener("click", () => byId("architectureOpen")?.click());

    document.querySelectorAll("[data-p4-filter]").forEach((btn) => {
      btn.onclick = () => {
        overviewFilter = btn.dataset.p4Filter;
        document.querySelectorAll("[data-p4-filter]").forEach((b) =>
          b.setAttribute("aria-pressed", b === btn ? "true" : "false")
        );
        renderOverview();
      };
    });
    byId("p4OverviewSearch")?.addEventListener("input", (e) => {
      overviewSearch = e.target.value;
      renderOverview();
    });
    byId("p4ResetOverviewFilter")?.addEventListener("click", () => {
      overviewFilter = "all";
      overviewSearch = "";
      byId("p4OverviewSearch").value = "";
      document.querySelectorAll("[data-p4-filter]").forEach((b) =>
        b.setAttribute("aria-pressed", b.dataset.p4Filter === "all" ? "true" : "false")
      );
      renderOverview();
    });
    byId("view-overview")?.addEventListener("click", (e) => {
      const go = e.target.closest("[data-p4-go]");
      if (go) switchTab(go.dataset.p4Go, true);
      const openCase = e.target.closest("[data-p4-open-case]");
      if (openCase) openCaseFromOverview(openCase.dataset.p4OpenCase);
    });

    document.querySelectorAll("[data-p4-preset]").forEach((btn) => {
      btn.onclick = () => {
        const p = btn.dataset.p4Preset;
        if (p === "baseline") {
          byId("capPayments").value = "672";
          byId("capSlots").value = "70";
          byId("capPrev").value = "5";
          byId("capValue").value = "80000";
          byId("capCost").value = "2500";
          byId("capDetect").value = "80";
          byId("capRecovery").value = "50";
          byId("capFpCost").value = "0";
        }
        if (p === "halved") { byId("capSlots").value = "35"; byId("capRecovery").value = "50"; }
        if (p === "zero") { byId("capSlots").value = "0"; }
        if (p === "zero_recovery") { byId("capRecovery").value = "0"; }
        renderCapacity();
      };
    });
    ["capPayments", "capSlots", "capPrev", "capValue", "capCost", "capDetect", "capRecovery", "capFpCost"].forEach((id) => {
      byId(id)?.addEventListener("input", renderCapacity);
    });

    byId("netCutoff")?.addEventListener("change", renderNetwork);
    byId("netFilter")?.addEventListener("change", renderNetwork);

    byId("labTopic")?.addEventListener("change", () => runLabTrace("pending"));
    byId("labMode")?.addEventListener("change", () => runLabTrace("pending"));
    byId("labRun")?.addEventListener("click", () => runLabTrace("pending"));
    byId("labAccept")?.addEventListener("click", () => runLabTrace("accepted"));
    byId("labDecline")?.addEventListener("click", () => runLabTrace("declined"));

    window.p4AfterRender = (activeCase) => {
      renderStage2(activeCase);
      if (activeTab === "overview") renderOverview();
    };

    renderStage2(typeof current !== "undefined" ? current : null);
    renderOverview();
    renderCapacity();
    renderNetwork();
    renderEvidenceCharts();
    runLabTrace("pending");

    const hash = location.hash.replace("#", "");
    switchTab(VALID_TABS.includes(hash) ? hash : "review", false);
  }

  init();
})();
