"""
generate_leads.py
=================
Produces synthetic inbound leads that mimic real B2B scientific-instrumentation
demand-gen patterns: a mix of strong hand-raisers, plausible-but-unclear leads,
adjacent-industry noise, and outright junk (vendors, students, spam).

IMPORTANT: this is *synthetic* data by design. No real CRM records are used
anywhere in this project — that's both an ethics/IP requirement and the reason
the methodology is portable across employers.

Usage:
    python -m src.generate_leads --n 80 --out data/leads.csv
"""
import argparse
import csv
import json
import random

random.seed(7)  # reproducible demo data

FIRST = ["Anna", "Tomáš", "Mei", "Raj", "Sofia", "Lukas", "Yuki", "Chloé", "Diego",
         "Ingrid", "Hiroshi", "Priya", "Marco", "Elena", "Sven", "Fatima", "Liam",
         "Noa", "Pieter", "Wei", "Camille", "Olufemi", "Hana", "Carlos"]
LAST = ["van Dijk", "Novak", "Chen", "Patel", "Rossi", "Müller", "Tanaka", "Dubois",
        "Silva", "Larsson", "Sato", "Sharma", "Bianchi", "Ivanova", "Berg", "Okafor",
        "O'Brien", "de Vries", "Zhang", "Moreau", "Adeyemi", "Kim", "Costa"]

# (company, country, type) tuples spanning fit levels
PHARMA = [
    ("Cerelon Biologics", "Netherlands", "biopharma"),
    ("Halденberg Pharma GmbH", "Germany", "pharma"),
    ("NordVax AB", "Sweden", "vaccine"),
    ("Asclepia CDMO", "Ireland", "CDMO"),
    ("Sterigen Fill-Finish", "Switzerland", "fill-finish"),
    ("Meridian Sterile Injectables Inc.", "USA", "sterile injectable"),
    ("Kyowa Lyo K.K.", "Japan", "lyophilization CDMO"),
    ("BioNexa Therapeutics", "USA", "biotech"),
    ("Indus Parenteral Pvt Ltd", "India", "generics"),
    ("Genova Drug Product S.p.A.", "Italy", "pharma"),
]
ADJACENT = [
    ("Delft Medical Devices B.V.", "Netherlands", "medical device"),
    ("University of Leuven", "Belgium", "academic"),
    ("FreshSeal Food Packaging", "France", "food packaging"),
    ("AuroraCosmetics Labs", "USA", "cosmetics"),
    ("Helix Research Institute", "UK", "research institute"),
]
JUNK = [
    ("RankBoost SEO Agency", "India", "agency"),
    ("", "", "none"),
    ("GrowthHack Partners", "USA", "marketing agency"),
    ("Self-employed", "Spain", "none"),
    ("QuickLeads Outreach", "Philippines", "vendor"),
]

HIGH_ROLES = ["QC Analyst", "QA Manager", "Analytical Scientist", "Validation Engineer",
              "Packaging Engineer", "Head of Quality Control", "Stability Lead",
              "Drug Product Scientist", "Lab Manager, Sterile Ops"]
MED_ROLES = ["PhD Researcher", "R&D Associate", "Process Technician", "Lab Assistant",
             "Innovation Manager", "Procurement Specialist"]
JUNK_ROLES = ["Outreach Specialist", "Student", "Link Building Manager",
              "Business Development (we offer SEO)", "Sales Rep"]

HIGH_MSGS = [
    "We're seeing variable residual oxygen in our lyophilized vials and need a non-destructive CCI method. What's the lead time on a headspace analyzer?",
    "Evaluating deterministic CCI options to align with USP <1207> for our pre-filled syringes. Can we book a technical demo?",
    "Need to measure moisture ingress in stoppered vials during stability. Do you support 100% inspection at line speed?",
    "Our fill-finish line needs headspace oxygen testing for a new biologic. Looking to compare against our current vacuum decay setup.",
    "Container closure integrity is a gap in our validation package — interested in laser headspace for parenteral products.",
]
MED_MSGS = [
    "Researching non-invasive gas analysis for a university project on pharmaceutical packaging.",
    "Curious about headspace analysis in general — exploring options for a future medical device line.",
    "Can you send general information about your instruments? Early days for us.",
    "We package nutraceuticals and wondered if moisture testing applies to our blister packs.",
]
JUNK_MSGS = [
    "I can get your website to page 1 of Google. Interested in a free SEO audit?",
    "Looking for an internship in analytical chemistry — do you have openings?",
    "Partnership proposal: we'd love to publish a guest post with a backlink.",
    "Increase your sales with our outbound lead-gen service. 200 meetings/month guaranteed.",
]
SOURCES = ["Contact form", "Webinar registration", "Whitepaper download",
           "Demo request", "Tradeshow scan", "Newsletter reply"]


def make_lead(kind: str) -> dict:
    first, last = random.choice(FIRST), random.choice(LAST)
    if kind == "high":
        company, country, ctype = random.choice(PHARMA)
        role = random.choice(HIGH_ROLES)
        msg = random.choice(HIGH_MSGS)
        src = random.choice(["Demo request", "Webinar registration", "Whitepaper download"])
        domain = company.lower().split()[0].replace(",", "") + ".com" if company else "gmail.com"
    elif kind == "medium":
        pool = ADJACENT + PHARMA[:3]
        company, country, ctype = random.choice(pool)
        role = random.choice(MED_ROLES + HIGH_ROLES[:2])
        msg = random.choice(MED_MSGS)
        src = random.choice(SOURCES)
        domain = (company.lower().split()[0].replace(",", "") + ".org") if company else "gmail.com"
    else:  # junk
        company, country, ctype = random.choice(JUNK)
        role = random.choice(JUNK_ROLES)
        msg = random.choice(JUNK_MSGS)
        src = random.choice(["Contact form", "Newsletter reply"])
        domain = "gmail.com" if not company else company.lower().split()[0] + ".biz"
    email = f"{first.lower()}.{last.split()[-1].lower()}@{domain}".replace(" ", "")
    return {
        "name": f"{first} {last}",
        "job_title": role,
        "company": company,
        "email": email,
        "country": country,
        "source": src,
        "message": msg,
        "_seed_kind": kind,  # ground-truth label, used only to measure accuracy
    }


def generate(n: int) -> list:
    # Realistic inbound mix: lots of noise, a minority of gold.
    plan = (["high"] * int(n * 0.35)) + (["medium"] * int(n * 0.35)) + (["junk"] * int(n * 0.30))
    while len(plan) < n:
        plan.append("medium")
    random.shuffle(plan)
    leads = [make_lead(k) for k in plan]
    for i, ld in enumerate(leads, 1):
        ld["lead_id"] = f"L{i:04d}"
    return leads


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=80)
    ap.add_argument("--out", default="data/leads.csv")
    args = ap.parse_args()
    leads = generate(args.n)
    cols = ["lead_id", "name", "job_title", "company", "email", "country",
            "source", "message", "_seed_kind"]
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(leads)
    print(f"Wrote {len(leads)} synthetic leads -> {args.out}")


if __name__ == "__main__":
    main()
