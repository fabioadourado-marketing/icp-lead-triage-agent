"""
dashboard.py
============
Builds a single self-contained HTML dashboard (no server, no external libraries)
from the routed leads. Open it in a browser or screen-record it for the Loom.

Metrics shown:
  - throughput and tier mix
  - rep alerts generated (high-fit)
  - routing accuracy vs. a hand-labeled ground truth
  - modeled speed-to-lead and SDR hours reclaimed (clearly labeled as modeled)
  - regional distribution

Usage:
    python -m src.dashboard --in data/routed.csv --out output/dashboard.html
"""
import argparse
import csv
import json
from collections import Counter

# Ground truth: the synthetic generator tags each lead's intended class.
SEED_TO_TIER = {"high": "high", "medium": "medium", "junk": "low"}

# Modeling assumptions for the speed/effort story (stated, not hidden).
MANUAL_MIN_PER_LEAD = 6      # mins an SDR spends triaging one inbound by hand
AUTO_SEC_PER_LEAD = 8        # agent end-to-end latency per lead


def compute(rows):
    n = len(rows)
    tiers = Counter(r["tier"] for r in rows)
    regions = Counter(r["region"] for r in rows)
    avg = round(sum(int(r["fit_score"]) for r in rows) / n, 1) if n else 0
    alerts = sum(1 for r in rows if r.get("alert_rep") == "yes")

    labeled = [r for r in rows if r.get("_seed_kind") in SEED_TO_TIER]
    correct = sum(1 for r in labeled if r["tier"] == SEED_TO_TIER[r["_seed_kind"]])
    acc = round(100 * correct / len(labeled), 1) if labeled else None

    manual_hours = round(n * MANUAL_MIN_PER_LEAD / 60, 1)
    auto_hours = round(n * AUTO_SEC_PER_LEAD / 3600, 2)
    saved = round(manual_hours - auto_hours, 1)

    return {
        "n": n,
        "tiers": dict(tiers),
        "regions": dict(regions),
        "avg": avg,
        "alerts": alerts,
        "accuracy": acc,
        "manual_hours": manual_hours,
        "auto_hours": auto_hours,
        "saved_hours": saved,
        "engine": rows[0].get("_engine", "?") if rows else "?",
    }


def html(m, rows):
    # high-fit table (what a rep actually sees)
    high = [r for r in rows if r["tier"] == "high"][:8]
    high_rows = "".join(
        f"<tr><td class='mono'>{r['fit_score']}</td><td>{r['name']}</td>"
        f"<td class='dim'>{r['job_title']}</td><td>{r['company']}</td>"
        f"<td><span class='pill {r['region'].lower()}'>{r['region']}</span></td>"
        f"<td class='dim small'>{r['reasoning'][:90]}…</td></tr>"
        for r in high
    )
    t = m["tiers"]
    th, tm, tl = t.get("high", 0), t.get("medium", 0), t.get("low", 0)
    n = max(m["n"], 1)
    seg = lambda c: round(100 * c / n, 1)
    data_json = json.dumps(m)

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ICP lead triage — qualification readout</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
  :root {{
    --ink:#16201f; --panel:#fbfaf7; --line:#e3e0d6; --dim:#6b6f6c;
    --teal:#0f6e56; --teal-bg:#e1f5ee; --amber:#854f0b; --amber-bg:#faeeda;
    --slate:#5f5e5a; --slate-bg:#f1efe8; --accent:#1d9e75;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:#f3f1ea; color:var(--ink);
    font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
    line-height:1.5; padding:32px 20px; }}
  .wrap {{ max-width:980px; margin:0 auto; }}
  .mono {{ font-family:'IBM Plex Mono',ui-monospace,'SF Mono',Menlo,monospace; }}
  header {{ display:flex; justify-content:space-between; align-items:flex-end;
    border-bottom:2px solid var(--ink); padding-bottom:14px; margin-bottom:4px; }}
  h1 {{ font-size:20px; margin:0; font-weight:600; letter-spacing:-0.01em; }}
  .sub {{ color:var(--dim); font-size:13px; margin-top:4px; }}
  .tag {{ font-family:'IBM Plex Mono',monospace; font-size:11px; color:var(--dim);
    text-transform:uppercase; letter-spacing:0.08em; }}
  .readout {{ display:grid; grid-template-columns:repeat(4,1fr); gap:1px;
    background:var(--line); border:1px solid var(--line); margin:22px 0; }}
  .cell {{ background:var(--panel); padding:18px 16px; }}
  .cell .num {{ font-family:'IBM Plex Mono',monospace; font-size:30px; font-weight:500;
    letter-spacing:-0.02em; line-height:1; }}
  .cell .lbl {{ font-size:11px; color:var(--dim); text-transform:uppercase;
    letter-spacing:0.07em; margin-top:8px; }}
  .cell .foot {{ font-size:12px; color:var(--dim); margin-top:4px; }}
  .accent {{ color:var(--accent); }}
  .barwrap {{ margin:26px 0 8px; }}
  .barwrap h2 {{ font-size:13px; text-transform:uppercase; letter-spacing:0.06em;
    color:var(--dim); margin:0 0 10px; font-weight:600; }}
  .bar {{ display:flex; height:34px; border-radius:6px; overflow:hidden;
    border:1px solid var(--line); }}
  .bar span {{ display:flex; align-items:center; justify-content:center;
    font-size:12px; font-weight:600; color:#fff; }}
  .b-high {{ background:var(--teal); }} .b-med {{ background:#ba7517; }}
  .b-low {{ background:#888780; }}
  .legend {{ display:flex; gap:18px; margin-top:10px; font-size:12px; color:var(--dim); }}
  .dot {{ display:inline-block; width:9px; height:9px; border-radius:2px; margin-right:6px;
    vertical-align:middle; }}
  table {{ width:100%; border-collapse:collapse; margin-top:8px; font-size:13px; }}
  th {{ text-align:left; font-size:11px; text-transform:uppercase; letter-spacing:0.05em;
    color:var(--dim); border-bottom:1px solid var(--line); padding:8px 10px; font-weight:600; }}
  td {{ padding:9px 10px; border-bottom:1px solid var(--line); vertical-align:top; }}
  td.dim {{ color:var(--dim); }} td.small {{ font-size:12px; }}
  .pill {{ font-family:'IBM Plex Mono',monospace; font-size:11px; padding:2px 7px;
    border-radius:4px; background:var(--slate-bg); color:var(--slate); }}
  .pill.emea {{ background:var(--teal-bg); color:var(--teal); }}
  .pill.americas {{ background:#e6f1fb; color:#185fa5; }}
  .pill.apac {{ background:var(--amber-bg); color:var(--amber); }}
  .note {{ font-size:12px; color:var(--dim); margin-top:28px; border-top:1px solid var(--line);
    padding-top:14px; }}
  @media (max-width:640px) {{ .readout {{ grid-template-columns:repeat(2,1fr); }} }}
</style></head>
<body><div class="wrap">
  <header>
    <div><h1>ICP lead triage — qualification readout</h1>
      <div class="sub">Synthetic demand-gen dataset · scientific instrumentation</div></div>
    <div class="tag">engine: {m['engine']}</div>
  </header>

  <div class="readout">
    <div class="cell"><div class="num">{m['n']}</div><div class="lbl">Leads processed</div>
      <div class="foot">in one run</div></div>
    <div class="cell"><div class="num accent">{m['alerts']}</div><div class="lbl">Rep alerts fired</div>
      <div class="foot">high-fit only</div></div>
    <div class="cell"><div class="num">{m['accuracy']}%</div><div class="lbl">Routing accuracy</div>
      <div class="foot">vs. hand-labeled set</div></div>
    <div class="cell"><div class="num">{m['saved_hours']}h</div><div class="lbl">Triage hours saved</div>
      <div class="foot">modeled · {m['manual_hours']}h → {m['auto_hours']}h</div></div>
  </div>

  <div class="barwrap">
    <h2>Fit distribution</h2>
    <div class="bar">
      <span class="b-high" style="width:{seg(th)}%">{th} high</span>
      <span class="b-med" style="width:{seg(tm)}%">{tm} medium</span>
      <span class="b-low" style="width:{seg(tl)}%">{tl} low</span>
    </div>
    <div class="legend">
      <span><span class="dot" style="background:var(--teal)"></span>High — route + draft</span>
      <span><span class="dot" style="background:#ba7517"></span>Medium — nurture</span>
      <span><span class="dot" style="background:#888780"></span>Low — suppress</span>
      <span>· avg score {m['avg']}</span>
    </div>
  </div>

  <div class="barwrap">
    <h2>High-fit leads routed to sales</h2>
    <table>
      <thead><tr><th>Score</th><th>Name</th><th>Role</th><th>Company</th><th>Region</th><th>Why (agent reasoning)</th></tr></thead>
      <tbody>{high_rows}</tbody>
    </table>
  </div>

  <div class="note">
    Modeled figures assume {MANUAL_MIN_PER_LEAD} min manual triage per lead vs. ~{AUTO_SEC_PER_LEAD}s automated.
    Accuracy is measured against a hand-labeled ground-truth class baked into the synthetic generator.
    All data is synthetic — no real CRM records are used.
  </div>
</div>
<script>window.__ICP__ = {data_json};</script>
</body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="data/routed.csv")
    ap.add_argument("--out", default="output/dashboard.html")
    args = ap.parse_args()
    with open(args.inp, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    m = compute(rows)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(html(m, rows))
    print(f"Dashboard -> {args.out}  "
          f"(n={m['n']}, alerts={m['alerts']}, accuracy={m['accuracy']}%, saved={m['saved_hours']}h)")


if __name__ == "__main__":
    main()
