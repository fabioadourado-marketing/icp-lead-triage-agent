"""
route_leads.py
==============
Turns a qualification verdict into an action and an owner. This is the "so what"
of the agent: high-fit leads get routed to a regional rep with an alert and a
drafted first touch; medium leads enter nurture; low leads are suppressed and
logged so nobody wastes a cycle on them.

Owner mapping is region -> rep. Swap in your real territory model.

Usage:
    python -m src.route_leads --in data/scored.csv --out data/routed.csv
"""
import argparse
import csv

OWNERS = {
    "EMEA": "rep.emea@example.com",
    "Americas": "rep.amer@example.com",
    "APAC": "rep.apac@example.com",
    "unknown": "demand.gen@example.com",  # holding queue for manual region triage
}

ACTIONS = {
    "high": "Route to rep + Slack alert + draft first-touch email",
    "medium": "Add to nurture track (application-aligned)",
    "low": "Suppress + log (no rep touch)",
}


def route(lead: dict) -> dict:
    tier = lead.get("tier", "low")
    region = lead.get("region", "unknown")
    return {
        "owner": OWNERS.get(region, OWNERS["unknown"]),
        "action": ACTIONS.get(tier, ACTIONS["low"]),
        "alert_rep": "yes" if tier == "high" else "no",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="data/scored.csv")
    ap.add_argument("--out", default="data/routed.csv")
    args = ap.parse_args()

    with open(args.inp, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = [{**r, **route(r)} for r in rows]

    cols = list(out[0].keys())
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)
    n_high = sum(1 for r in out if r["alert_rep"] == "yes")
    print(f"Routed {len(out)} leads -> {args.out}  ({n_high} rep alerts)")


if __name__ == "__main__":
    main()
