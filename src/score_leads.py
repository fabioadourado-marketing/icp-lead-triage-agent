"""
score_leads.py
==============
Scores each lead against the ICP rubric.

Two paths:
  1. CLAUDE PATH (the product): sends the rubric + lead to the Anthropic Messages
     API and parses strict JSON back. This is the part that reads nuance from
     free-text the way a human SDR would. Runs when ANTHROPIC_API_KEY is set.
  2. OFFLINE PATH (demo fallback): a transparent keyword/heuristic scorer so the
     pipeline runs end-to-end with no API key — useful for CI, screenshots, and
     this repo's committed sample data. It approximates the rubric; it is NOT the
     product. The Claude path is what you'd ship.

Usage:
    python -m src.score_leads --in data/leads.csv --out data/scored.csv          # auto
    python -m src.score_leads --in data/leads.csv --out data/scored.csv --offline # force heuristic
"""
import argparse
import csv
import json
import os
import re

from .icp_rubric import SYSTEM_PROMPT, SIGNALS, user_prompt

MODEL = os.environ.get("ICP_MODEL", "claude-sonnet-4-6")


# ---------------------------------------------------------------------------
# Path 1 — Claude (the real thing)
# ---------------------------------------------------------------------------
def claude_score(lead: dict) -> dict:
    from anthropic import Anthropic  # imported lazily so offline mode needs no dep
    client = Anthropic()
    resp = client.messages.create(
        model=MODEL,
        max_tokens=400,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt(lead)}],
    )
    text = "".join(b.text for b in resp.content if b.type == "text").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    data = json.loads(text)
    data["_engine"] = MODEL
    return data


# ---------------------------------------------------------------------------
# Path 2 — offline heuristic (clearly labeled approximation)
# ---------------------------------------------------------------------------
def _hits(text: str, terms) -> list:
    t = text.lower()
    return [w for w in terms if w.lower() in t]


HANDRAISER_PHRASES = [
    "lead time", "book a", "demo", "we need", "we're seeing", "evaluating",
    "compare", "gap in our validation", "need to measure", "need a", "looking to",
]


def heuristic_score(lead: dict) -> dict:
    fields = ("job_title", "company", "message", "email", "country")
    blob = " ".join(str(lead.get(k, "")) for k in fields)
    low = blob.lower()

    dq = _hits(low, SIGNALS["disqualifiers"])
    role_hits = _hits(low, SIGNALS["high_fit_roles"])
    co_hits = _hits(low, SIGNALS["high_fit_company_types"])
    app_hits = _hits(low, SIGNALS["high_fit_applications"])
    med_hits = _hits(low, SIGNALS["medium_signals"])
    handraiser = any(p in low for p in HANDRAISER_PHRASES)

    # Tier first (rubric-style), then place a representative score in the band.
    # This mirrors how the Claude path reasons: a real application + buying intent
    # is a buyer; adjacent/early signals are nurture; vendors/students are out.
    if dq and not app_hits:
        tier = "low"
        score = max(3, 16 - 4 * len(dq))
    elif app_hits and (handraiser or role_hits):
        tier = "high"
        score = min(98, 76 + 5 * len(app_hits) + 3 * len(role_hits) + (5 if handraiser else 0))
    elif app_hits or role_hits or (co_hits and med_hits):
        tier = "medium"
        score = min(72, 46 + 8 * len(app_hits) + 6 * len(role_hits) + 4 * len(med_hits))
    elif med_hits or co_hits:
        tier = "medium"
        score = min(66, 44 + 5 * len(med_hits) + 4 * len(co_hits))
    else:
        tier = "low"
        score = 14

    # product interest
    if any(a in low for a in ("cci", "headspace", "container closure", "1207")):
        interest = "CCI / headspace"
    elif any(a in low for a in ("moisture", "oxygen", "ingress")):
        interest = "moisture/oxygen"
    else:
        interest = "unclear"

    # funnel stage
    if any(w in low for w in ("lead time", "demo", "book", "need", "evaluating", "compare")):
        stage = "hand_raiser" if any(w in low for w in ("need", "lead time", "demo")) else "evaluating"
    elif med_hits:
        stage = "early_research"
    else:
        stage = "not_a_fit" if tier == "low" else "early_research"

    # region
    region = "unknown"
    for reg, hints in SIGNALS["region_hints"].items():
        if any(h in low for h in hints):
            region = reg
            break

    parts = []
    if app_hits:
        parts.append(f"application signal ({', '.join(app_hits[:2])})")
    if role_hits:
        parts.append(f"qualifying role ({role_hits[0]})")
    if co_hits:
        parts.append(f"target company type ({co_hits[0]})")
    if dq:
        parts.append(f"disqualifier present ({dq[0]})")
    if not parts:
        parts.append("no strong ICP signals in the text")
    reasoning = ("Offline heuristic: " + "; ".join(parts) + ".").capitalize()

    return {
        "fit_score": int(score),
        "tier": tier,
        "product_interest": interest,
        "funnel_stage": stage,
        "region": region,
        "reasoning": reasoning,
        "_engine": "offline-heuristic",
    }


def score_lead(lead: dict, offline: bool) -> dict:
    if offline or not os.environ.get("ANTHROPIC_API_KEY"):
        return heuristic_score(lead)
    try:
        return claude_score(lead)
    except Exception as e:  # never lose a lead to an API blip
        out = heuristic_score(lead)
        out["reasoning"] += f"  [fell back to heuristic: {type(e).__name__}]"
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="data/leads.csv")
    ap.add_argument("--out", default="data/scored.csv")
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    with open(args.inp, encoding="utf-8") as f:
        leads = list(csv.DictReader(f))

    rows = []
    for ld in leads:
        verdict = score_lead(ld, args.offline)
        rows.append({**ld, **verdict})

    cols = list(rows[0].keys())
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    engine = rows[0].get("_engine", "?")
    print(f"Scored {len(rows)} leads with [{engine}] -> {args.out}")


if __name__ == "__main__":
    main()
