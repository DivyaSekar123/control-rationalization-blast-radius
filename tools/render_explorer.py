"""Generate zero-CDN interactive GitHub Pages report explorer at docs/index.html."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from control_blast_radius.adapter import (  # noqa: E402
    load_crosswalk_bundle,
    load_evidence_bundle,
    report_to_dict,
)
from control_blast_radius.config import load_policy  # noqa: E402
from control_blast_radius.engine import evaluate_corpus  # noqa: E402

OUT_HTML = ROOT / "docs" / "index.html"


def main() -> int:
    policy = load_policy(ROOT / "configs" / "policy.json")
    families, clauses = load_crosswalk_bundle(ROOT / "data" / "controls_crosswalk.json")
    evidence = load_evidence_bundle(ROOT / "data" / "evidence_bundle.json")
    report = report_to_dict(evaluate_corpus(families, clauses, evidence, policy))
    metrics = json.loads((ROOT / "docs" / "metrics.json").read_text(encoding="utf-8"))["metrics"]

    embedded_data = json.dumps({"report": report, "metrics": metrics})

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>control-rationalization-blast-radius | Interactive Explorer</title>
<style>
  :root {{
    --bg: #0b1220; --card: #111c33; --border: #1e293b;
    --text: #e2e8f0; --muted: #94a3b8; --accent: #38bdf8;
    --danger: #f43f5e; --ok: #34d399; --warn: #fbbf24;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: system-ui, -apple-system, Segoe UI, sans-serif;
    background: var(--bg); color: var(--text); line-height: 1.5;
  }}
  .wrap {{ max-width: 1120px; margin: 0 auto; padding: 28px 20px 60px; }}
  h1 {{ margin: 0 0 6px; font-size: 28px; color: #f8fafc; }}
  .sub {{ color: var(--muted); margin: 0 0 24px; font-size: 15px; }}
  .kpis {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 14px; margin-bottom: 24px;
  }}
  .kpi {{
    background: var(--card); border: 1px solid var(--border);
    border-radius: 10px; padding: 16px;
  }}
  .kpi .val {{ font-size: 28px; font-weight: 700; color: var(--accent); }}
  .kpi .val.bad {{ color: var(--danger); }}
  .kpi .val.ok {{ color: var(--ok); }}
  .kpi .lbl {{ font-size: 13px; color: var(--muted); margin-top: 4px; }}
  .controls {{
    display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 16px; align-items: center;
  }}
  select, input {{
    background: var(--card); color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 8px 12px; font-size: 14px;
  }}
  .card {{
    background: var(--card); border: 1px solid var(--border);
    border-radius: 10px; padding: 18px; margin-bottom: 20px; overflow-x: auto;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); }}
  th {{ color: var(--muted); font-weight: 600; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11px; font-weight: 700;
  }}
  .badge.fail {{ background: rgba(244,63,94,0.18); color: #fda4af; }}
  .badge.pass {{ background: rgba(52,211,153,0.18); color: #6ee7b7; }}
  .badge.stale {{ background: rgba(251,191,36,0.2); color: #fde68a; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>control-rationalization-blast-radius</h1>
  <p class="sub">Zero-CDN interactive audit explorer. Data embedded from
    deterministic offline runs (policy v{report["policy_version"]}).</p>
  <div class="kpis" id="kpis"></div>
  <div class="card">
    <h2>Top Blast-Radius Control Families</h2>
    <table id="blast-table">
      <thead>
        <tr>
          <th>Family</th><th>Domain</th><th>Criticality</th>
          <th>Impacted / Mapped</th><th>Silent Failures</th><th>Affected Frameworks</th>
        </tr>
      </thead>
      <tbody></tbody>
    </table>
  </div>
  <div class="card">
    <h2>Clause-Level Evidence Evaluation</h2>
    <div class="controls">
      <select id="fw-filter"><option value="">All frameworks</option></select>
      <select id="status-filter">
        <option value="all">All clauses</option>
        <option value="false_assurance">Silent false assurance only</option>
        <option value="stale">Stale evidence only</option>
        <option value="scope">Scope mismatch only</option>
        <option value="pass">True PASS only</option>
      </select>
      <input id="search-box" type="search" placeholder="Search family, control ref, gap...">
      <span id="row-count" style="color: var(--muted); font-size: 13px;"></span>
    </div>
    <table id="eval-table">
      <thead>
        <tr>
          <th>Family</th><th>Framework</th><th>Control Ref</th>
          <th>Parent</th><th>Actual</th><th>Flags</th><th>Gap Summary</th>
        </tr>
      </thead>
      <tbody></tbody>
    </table>
  </div>
</div>
<script>
const DATA = {embedded_data};
const s = DATA.report.summary;
const m = DATA.metrics;
const kpis = [
  ["Silent False Assurance",
   `${{s.false_assurance_clauses}}/${{s.naive_passing_clauses}} (${{s.false_assurance_rate_pct}}%)`,
   "bad"],
  ["Audit Hours Saved (Safe)", `${{s.hours_saved_safe}}h (${{m.hours_saved_safe_pct}}%)`, "ok"],
  ["Critical Families (>=3 fw)",
   `${{s.critical_blast_radius_families}} of ${{s.total_families}}`, "bad"],
  ["Tests & Line Coverage", `${{m.tests_total}} tests / ${{m.coverage_line_pct}}%`, "ok"]
];
document.getElementById("kpis").innerHTML = kpis.map(([lbl, val, cls]) =>
  `<div class="kpi"><div class="val ${{cls}}">${{val}}</div><div class="lbl">${{lbl}}</div></div>`
).join("");

document.querySelector("#blast-table tbody").innerHTML =
  DATA.report.blast_radius.slice(0, 8).map(b =>
  `<tr>
    <td><strong>${{b.family_id}}</strong></td>
    <td>${{b.domain}}</td>
    <td>${{b.criticality}}</td>
    <td>${{b.impacted_frameworks}} / ${{b.mapped_frameworks}}</td>
    <td>${{b.silent_failures}}</td>
    <td>${{b.affected_framework_names.join(", ") || "none"}}</td>
  </tr>`
).join("");

const fwFilter = document.getElementById("fw-filter");
Object.keys(DATA.report.framework_summary).forEach(fw => {{
  const opt = document.createElement("option");
  opt.value = fw; opt.textContent = fw; fwFilter.appendChild(opt);
}});

function renderRows() {{
  const fw = fwFilter.value;
  const st = document.getElementById("status-filter").value;
  const q = document.getElementById("search-box").value.toLowerCase();
  const rows = DATA.report.evaluations.filter(ev => {{
    if (fw && ev.framework !== fw) return false;
    if (st === "false_assurance" && !ev.false_assurance) return false;
    if (st === "stale" && !ev.stale_evidence) return false;
    if (st === "scope" && !ev.scope_mismatch) return false;
    if (st === "pass" && ev.actual_status !== "PASS") return false;
    if (q) {{
      const hay = `${{ev.family_id}} ${{ev.control_ref}} ${{ev.framework}}
        ${{ev.gap_summary}}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});
  document.getElementById("row-count").textContent = `${{rows.length}} clauses shown`;
  document.querySelector("#eval-table tbody").innerHTML = rows.map(ev => {{
    const flags = [];
    if (ev.false_assurance) flags.push('<span class="badge fail">SILENT</span>');
    if (ev.stale_evidence) flags.push('<span class="badge stale">STALE</span>');
    if (ev.scope_mismatch) flags.push('<span class="badge fail">SCOPE</span>');
    if (!flags.length && ev.actual_status === "PASS")
      flags.push('<span class="badge pass">OK</span>');
    return `<tr>
      <td>${{ev.family_id}}</td>
      <td>${{ev.framework}}</td>
      <td>${{ev.control_ref}}</td>
      <td>${{ev.parent_status}}</td>
      <td><span class="badge ${{ev.actual_status === 'PASS' ? 'pass' : 'fail'}}">
        ${{ev.actual_status}}</span></td>
      <td>${{flags.join(" ")}}</td>
      <td>${{ev.gap_summary}}</td>
    </tr>`;
  }}).join("");
}}
fwFilter.addEventListener("change", renderRows);
document.getElementById("status-filter").addEventListener("change", renderRows);
document.getElementById("search-box").addEventListener("input", renderRows);
renderRows();
</script>
</body>
</html>
"""
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Generated zero-CDN interactive explorer: {OUT_HTML.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
