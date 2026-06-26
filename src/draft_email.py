"""
draft_email.py
==============
For high-fit leads only, drafts a personalized first-touch email the rep can
review and send. The Claude path writes from the lead's actual stated problem;
the offline path uses a tasteful template so the demo still produces drafts.

A drafted touch is a suggestion for the rep, never an auto-send — keep a human
in the loop on outbound in a regulated market.

Usage:
    python -m src.draft_email --in data/routed.csv --out output/drafts.md
"""
import argparse
import csv
import os

MODEL = os.environ.get("ICP_MODEL", "claude-sonnet-4-6")

DRAFT_SYSTEM = """You write concise, technically credible first-touch emails for a sales rep \
selling laser headspace / container closure integrity (CCI) instruments to pharma manufacturers. \
Tone: helpful peer, not salesy. 90 words max. Reference the prospect's specific stated problem. \
One clear, low-friction call to action (a short technical call). No hype, no exclamation marks. \
Return only the email body, starting with 'Hi <first name>,'."""


def claude_draft(lead: dict) -> str:
    from anthropic import Anthropic
    client = Anthropic()
    first = lead.get("name", "there").split()[0]
    prompt = (
        f"Prospect: {lead.get('name')}, {lead.get('job_title')} at {lead.get('company')}.\n"
        f"Their message: \"{lead.get('message')}\"\n"
        f"Their inferred interest: {lead.get('product_interest')}.\n"
        f"Write the first-touch email to {first}."
    )
    resp = client.messages.create(
        model=MODEL, max_tokens=300, system=DRAFT_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in resp.content if b.type == "text").strip()


def template_draft(lead: dict) -> str:
    first = lead.get("name", "there").split()[0]
    interest = lead.get("product_interest", "your application")
    company = lead.get("company", "your team")
    return (
        f"Hi {first},\n\n"
        f"Thanks for reaching out about {interest}. Teams in situations like {company}'s usually "
        f"want to confirm a non-destructive method that holds up in validation before committing — "
        f"so rather than send a brochure, I'd suggest a short technical call where we walk through "
        f"how the measurement maps to your specific setup and where it fits against your current "
        f"approach.\n\n"
        f"Would a 20-minute call next week be useful? Happy to bring an application scientist.\n\n"
        f"Best,\nAlex"
    )


def draft(lead: dict) -> str:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return template_draft(lead)
    try:
        return claude_draft(lead)
    except Exception:
        return template_draft(lead)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="data/routed.csv")
    ap.add_argument("--out", default="output/drafts.md")
    args = ap.parse_args()

    with open(args.inp, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("tier") == "high"]

    with open(args.out, "w", encoding="utf-8") as f:
        f.write("# First-touch drafts (high-fit leads)\n\n")
        f.write("_Drafts for rep review — not auto-sent._\n\n")
        for r in rows:
            f.write(f"## {r['name']} — {r['job_title']}, {r['company']}\n")
            f.write(f"- Score {r['fit_score']} · {r['product_interest']} · owner {r['owner']}\n\n")
            f.write("```\n" + draft(r) + "\n```\n\n")
    print(f"Drafted {len(rows)} first-touch emails -> {args.out}")


if __name__ == "__main__":
    main()
