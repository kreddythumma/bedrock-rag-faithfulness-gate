"""Builds the zero-CDN interactive GitHub Pages explorer at docs/index.html.

Embeds docs/metrics.json and docs/experiments/*.json directly as inline JSON so
reviewers can filter all 48 banking QA verdicts, inspect threshold sweeps and
resolution floors, and toggle light/dark themes with zero external requests.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs"
EXP_DIR = DOCS_DIR / "experiments"

CSS_BLOCK = """
:root {
  --bg: #070b14;
  --surface: rgba(15, 23, 42, 0.72);
  --surface-solid: #0f172a;
  --border: rgba(148, 163, 184, 0.18);
  --text: #f1f5f9;
  --muted: #94a3b8;
  --accent: #38bdf8;
  --accent-2: #818cf8;
  --green: #34d399;
  --red: #f87171;
  --amber: #fbbf24;
  --shadow: 0 20px 50px rgba(2, 6, 23, 0.45);
}
[data-theme="light"] {
  --bg: #f1f5f9;
  --surface: rgba(255, 255, 255, 0.82);
  --surface-solid: #ffffff;
  --border: rgba(15, 23, 42, 0.12);
  --text: #0f172a;
  --muted: #475569;
  --accent: #0284c7;
  --accent-2: #4f46e5;
  --green: #059669;
  --red: #dc2626;
  --amber: #d97706;
  --shadow: 0 14px 36px rgba(15, 23, 42, 0.08);
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.55;
  transition: background 0.25s ease, color 0.25s ease;
}
.hero {
  position: relative;
  overflow: hidden;
  padding: 56px 24px 44px;
  border-bottom: 1px solid var(--border);
  background:
    radial-gradient(circle at 15% 20%, rgba(56, 189, 248, 0.24), transparent 42%),
    radial-gradient(circle at 82% 18%, rgba(129, 140, 248, 0.24), transparent 45%),
    radial-gradient(circle at 55% 90%, rgba(52, 211, 153, 0.16), transparent 45%);
  animation: meshShift 14s ease-in-out infinite alternate;
}
@keyframes meshShift {
  0% { background-position: 0% 0%, 100% 0%, 50% 100%; }
  100% { background-position: 12% 14%, 86% 10%, 42% 88%; }
}
.container { max-width: 1180px; margin: 0 auto; padding: 0 20px; }
.topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 24px;
}
.pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 14px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface);
  backdrop-filter: blur(12px);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: var(--accent);
}
.theme-btn {
  cursor: pointer;
  padding: 8px 16px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  font-weight: 600;
  font-size: 13px;
  backdrop-filter: blur(12px);
}
.hero h1 {
  margin: 0 0 12px;
  font-size: clamp(28px, 4.4vw, 46px);
  letter-spacing: -0.02em;
  background: linear-gradient(90deg, var(--accent), var(--accent-2), var(--green));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.hero p {
  max-width: 820px;
  margin: 0;
  font-size: 17px;
  color: var(--muted);
}
.bento {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px;
  margin: 28px 0 36px;
}
.card {
  background: var(--surface);
  backdrop-filter: blur(16px);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 20px;
  box-shadow: var(--shadow);
}
.kpi-label {
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muted);
}
.kpi-val {
  font-size: 32px;
  font-weight: 800;
  margin: 8px 0 4px;
}
.kpi-sub { font-size: 13px; color: var(--muted); }
.c-red { color: var(--red); }
.c-green { color: var(--green); }
.c-amber { color: var(--amber); }
.c-blue { color: var(--accent); }
.tabs {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 18px;
}
.tab-btn {
  cursor: pointer;
  padding: 10px 16px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--muted);
  font-weight: 700;
  font-size: 13px;
}
.tab-btn.active {
  background: var(--accent);
  color: #ffffff;
  border-color: transparent;
}
.panel { display: none; }
.panel.active { display: block; }
.controls {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 16px;
  align-items: center;
}
.filter-btn {
  cursor: pointer;
  padding: 7px 12px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface-solid);
  color: var(--text);
  font-size: 12px;
  font-weight: 600;
}
.filter-btn.active {
  background: var(--accent-2);
  color: #ffffff;
  border-color: transparent;
}
.search-input {
  flex: 1;
  min-width: 220px;
  padding: 8px 14px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--surface-solid);
  color: var(--text);
  font-size: 13px;
}
.table-wrap { overflow-x: auto; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
th, td {
  text-align: left;
  padding: 11px 12px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
th {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--muted);
}
.badge {
  display: inline-block;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  white-space: nowrap;
}
.b-allow { background: rgba(16, 185, 129, 0.18); color: var(--green); }
.b-abstain { background: rgba(245, 158, 11, 0.20); color: var(--amber); }
.b-reject { background: rgba(239, 68, 68, 0.18); color: var(--red); }
.chart-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 18px;
}
.chart-grid img {
  width: 100%;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: #ffffff;
}
footer {
  margin: 44px 0 28px;
  text-align: center;
  font-size: 13px;
  color: var(--muted);
}
"""

JS_BLOCK = """
const DATA = window.__GATE_DATA__;

function badgeClass(verdict) {
  if (verdict === "ALLOW") return "badge b-allow";
  if (verdict === "ABSTAIN") return "badge b-abstain";
  return "badge b-reject";
}

function renderCases(category, query) {
  const body = document.getElementById("cases-body");
  const q = (query || "").toLowerCase().trim();
  const rows = DATA.exp1.cases.filter((c) => {
    const catOk = category === "all" || c.category === category;
    const qOk =
      !q ||
      c.case_id.toLowerCase().includes(q) ||
      c.query.toLowerCase().includes(q) ||
      c.cited_chunk_id.toLowerCase().includes(q) ||
      c.faithfulness_verdict.toLowerCase().includes(q);
    return catOk && qOk;
  });
  document.getElementById("case-count").textContent =
    rows.length + " of " + DATA.exp1.cases.length + " cases";
  body.innerHTML = rows
    .map(
      (c) => `<tr>
        <td><strong>${c.case_id}</strong><br><span
          style="color:var(--muted)">${c.category}</span></td>
        <td>${c.query}<br><code style="color:var(--accent)">${c.cited_chunk_id}</code></td>
        <td><span class="${badgeClass(c.baseline_verdict)}">${c.baseline_verdict}</span></td>
        <td>
          <span class="${badgeClass(c.faithfulness_verdict)}">${c.faithfulness_verdict}</span>
        </td>
        <td>${c.cosine_similarity.toFixed(4)} / ${c.entailment_score.toFixed(4)}</td>
        <td><code>${c.reason_codes.join(", ")}</code></td>
      </tr>`
    )
    .join("");
}

function renderSweep() {
  const body = document.getElementById("sweep-body");
  body.innerHTML = DATA.exp2.sweep
    .map(
      (p) => `<tr>
        <td><strong>${p.threshold.toFixed(2)}</strong></td>
        <td>${p.grounded_recall_pct.toFixed(2)}%</td>
        <td>${p.unsupported_pass_rate_pct.toFixed(2)}%</td>
        <td>${p.ambiguous_abstention_rate_pct.toFixed(2)}%</td>
        <td>${p.overall_abstention_rate_pct.toFixed(2)}%</td>
        <td>${p.net_cost_per_100 >= 0 ? "+" : ""}${p.net_cost_per_100.toFixed(2)}</td>
      </tr>`
    )
    .join("");
}

function renderDistractors() {
  const body = document.getElementById("dist-body");
  body.innerHTML = DATA.exp3.levels
    .map(
      (r) => `<tr>
        <td><strong>${r.distractors_injected}</strong></td>
        <td>${r.total_chunks}</td>
        <td>${r.top1_active_recall_pct.toFixed(2)}%</td>
        <td>${r.topk_active_recall_pct.toFixed(2)}%</td>
        <td>${r.gate_grounded_allow_pct.toFixed(2)}%</td>
        <td>${r.gate_abstain_pct.toFixed(2)}%</td>
      </tr>`
    )
    .join("");
}

function renderFloor() {
  const body = document.getElementById("floor-body");
  body.innerHTML = DATA.exp4.report.target_claims
    .map(
      (c) => `<tr>
        <td>&lt;= ${c.target_max_error_pct.toFixed(2)}%</td>
        <td><span class="${c.supported_by_sample ? "badge b-allow" : "badge b-reject"}">${
          c.supported_by_sample ? "SUPPORTED" : "UNSUPPORTED"
        }</span></td>
        <td>N &gt;= ${c.min_n_for_1_over_n_floor}</td>
        <td>N &gt;= ${c.min_n_for_95pct_confidence}</td>
      </tr>`
    )
    .join("");
}

let activeCategory = "all";
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("panel-" + btn.dataset.tab).classList.add("active");
  });
});
document.querySelectorAll(".filter-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    activeCategory = btn.dataset.cat;
    renderCases(activeCategory, document.getElementById("case-search").value);
  });
});
document.getElementById("case-search").addEventListener("input", (e) => {
  renderCases(activeCategory, e.target.value);
});
document.getElementById("theme-toggle").addEventListener("click", () => {
  const html = document.documentElement;
  const next = html.getAttribute("data-theme") === "light" ? "dark" : "light";
  html.setAttribute("data-theme", next);
});

renderCases("all", "");
renderSweep();
renderDistractors();
renderFloor();
"""


def main() -> int:
    metrics = json.loads((DOCS_DIR / "metrics.json").read_text(encoding="utf-8"))["metrics"]
    exp1 = json.loads((EXP_DIR / "exp1_gate_comparison.json").read_text(encoding="utf-8"))
    exp2 = json.loads((EXP_DIR / "exp2_abstention_sweep.json").read_text(encoding="utf-8"))
    exp3 = json.loads((EXP_DIR / "exp3_distractor_sensitivity.json").read_text(encoding="utf-8"))
    exp4 = json.loads((EXP_DIR / "exp4_resolution_floor.json").read_text(encoding="utf-8"))

    embedded = json.dumps(
        {"metrics": metrics, "exp1": exp1, "exp2": exp2, "exp3": exp3, "exp4": exp4}
    )

    html = f"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>bedrock-rag-faithfulness-gate | Interactive Evidence Explorer</title>
  <style>{CSS_BLOCK}</style>
</head>
<body>
  <header class="hero">
    <div class="container">
      <div class="topbar">
        <span class="pill">AMAZON BEDROCK &bull; BANKING RAG FAITHFULNESS GATE</span>
        <button id="theme-toggle" class="theme-btn" type="button">Toggle Light / Dark</button>
      </div>
      <h1>bedrock-rag-faithfulness-gate</h1>
      <p>
        High mean vector cosine similarity cannot separate a grounded banking answer from a
        superseded policy or a negated threshold inversion. Explore all
          {metrics['eval_cases_total']}
        verified banking QA cases, four deterministic experiments, and the 1/N resolution floor.
      </p>
    </div>
  </header>

  <main class="container">
    <section class="bento">
      <div class="card">
        <div class="kpi-label">Baseline Unsafe Pass Rate</div>
        <div class="kpi-val c-red">{metrics['baseline_unsafe_pass_pct']}%</div>
        <div class="kpi-sub">Mean cosine {metrics['baseline_mean_cosine_failures']} on
          failures</div>
      </div>
      <div class="card">
        <div class="kpi-label">Faithfulness Gate Unsafe Pass</div>
        <div class="kpi-val c-green">{metrics['faithfulness_unsafe_pass_pct']}%</div>
        <div class="kpi-sub">{metrics['faithfulness_grounded_recall_pct']}% grounded recall</div>
      </div>
      <div class="card">
        <div class="kpi-label">Uncomfortable Truth (gap=0.05)</div>
        <div class="kpi-val c-amber">{metrics['default_ambiguous_abstain_pct']}%</div>
        <div class="kpi-sub">Ambiguous abstention (gap=0.25 drops recall to
          {metrics['strict_grounded_recall_pct']}%)</div>
      </div>
      <div class="card">
        <div class="kpi-label">Clean Resolution Floor (N={metrics['clean_corpus_n']})</div>
        <div class="kpi-val c-blue">{metrics['clean_resolution_floor_pct']}%</div>
        <div class="kpi-sub">{metrics['clean_observed_failures']}/30 observed; 95% upper
          {metrics['clean_upper_bound_95_pct']}%</div>
      </div>
      <div class="card">
        <div class="kpi-label">Offline Verified Suite</div>
        <div class="kpi-val c-blue">{metrics['tests_total']} tests</div>
        <div class="kpi-sub">{metrics['coverage_line_pct']}% AST line coverage</div>
      </div>
    </section>

    <div class="tabs">
      <button class="tab-btn active" data-tab="cases" type="button">Query-Verdict Explorer
        (48)</button>
      <button class="tab-btn" data-tab="sweep" type="button">Exp 2: Abstention Cost Sweep</button>
      <button class="tab-btn" data-tab="dist" type="button">Exp 3: Distractor Sensitivity</button>
      <button class="tab-btn" data-tab="floor" type="button">Exp 4: Resolution Floor</button>
      <button class="tab-btn" data-tab="charts" type="button">Charts &amp; Architecture</button>
    </div>

    <section id="panel-cases" class="panel active card">
      <div class="controls">
        <button class="filter-btn active" data-cat="all" type="button">All (48)</button>
        <button class="filter-btn" data-cat="grounded_active" type="button">Grounded Active
          (14)</button>
        <button class="filter-btn" data-cat="superseded_policy" type="button">Superseded
          (10)</button>
        <button class="filter-btn" data-cat="numeric_contradiction" type="button">Contradiction
          (8)</button>
        <button class="filter-btn" data-cat="fluent_hallucination" type="button">Hallucination
          (8)</button>
        <button class="filter-btn" data-cat="ambiguous_query" type="button">Ambiguous (8)</button>
        <input id="case-search" class="search-input" type="search" placeholder="Search case ID,
          query, chunk, verdict...">
        <span id="case-count" style="font-size:12px;color:var(--muted)"></span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Case</th>
              <th>Query &amp; Cited Chunk</th>
              <th>Baseline</th>
              <th>Faithfulness Gate</th>
              <th>Cosine / Entail</th>
              <th>Reason Codes</th>
            </tr>
          </thead>
          <tbody id="cases-body"></tbody>
        </table>
      </div>
    </section>

    <section id="panel-sweep" class="panel card">
      <h3>Exp 2: Ambiguity-Gap Sweep (Abstention Gain vs Grounded Recall Cost)</h3>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>max_ambiguity_gap</th>
              <th>Grounded Recall</th>
              <th>Unsafe Pass</th>
              <th>Ambiguous Abstain</th>
              <th>Overall Abstain</th>
              <th>Net Cost / 100</th>
            </tr>
          </thead>
          <tbody id="sweep-body"></tbody>
        </table>
      </div>
    </section>

    <section id="panel-dist" class="panel card">
      <h3>Exp 3: Near-Duplicate Numeric Distractor Sensitivity</h3>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Distractors Injected</th>
              <th>Total Chunks</th>
              <th>Top-1 Active Recall</th>
              <th>Top-3 Active Recall</th>
              <th>Gate Grounded Allow</th>
              <th>Gate Abstain</th>
            </tr>
          </thead>
          <tbody id="dist-body"></tbody>
        </table>
      </div>
    </section>

    <section id="panel-floor" class="panel card">
      <h3>Exp 4: Clean Corpus Resolution Floor (N={metrics['clean_corpus_n']}, 0 observed
        failures)</h3>
      <p style="color:var(--muted);margin-top:0">
        Zero observed failures in {metrics['clean_corpus_n']} clean cases establishes a
        {metrics['clean_resolution_floor_pct']}% 1/N floor ({metrics['clean_upper_bound_95_pct']}%
        95% upper bound). Strict SLA error claims require larger verification corpora.
      </p>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Target Max Error Claim</th>
              <th>Status at N=30</th>
              <th>Min N (1/N Floor)</th>
              <th>Min N (95% Confidence)</th>
            </tr>
          </thead>
          <tbody id="floor-body"></tbody>
        </table>
      </div>
    </section>

    <section id="panel-charts" class="panel card">
      <h3>Measured Charts and Architecture</h3>
      <div class="chart-grid">
        <img src="charts/exp1_gate_comparison.png" alt="Exp 1 Gate Comparison">
        <img src="charts/exp2_abstention_tradeoff.png" alt="Exp 2 Abstention Sweep">
        <img src="charts/exp3_distractor_sensitivity.png" alt="Exp 3 Distractor Sensitivity">
        <img src="architecture.svg" alt="Architecture Diagram">
      </div>
    </section>
  </main>

  <footer>
    Built by Keerthi Reddy Thumma (kreddythumma) &bull; Zero-CDN static explorer from
      docs/metrics.json
  </footer>

  <script>window.__GATE_DATA__ = {embedded};</script>
  <script>{JS_BLOCK}</script>
</body>
</html>
"""
    out = DOCS_DIR / "index.html"
    out.write_text(html, encoding="utf-8")
    print(f"Built {out.relative_to(ROOT)} ({round(out.stat().st_size / 1024.0, 1)} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
