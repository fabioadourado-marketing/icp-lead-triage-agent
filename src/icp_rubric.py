"""
icp_rubric.py
=============
The single most important file in this project.

Everything else is plumbing. This is where domain judgment about what a *good*
lead looks like for a B2B scientific-instrumentation business gets encoded as a
rubric the model can apply consistently, at scale, to messy free-text input.

The rubric is written for laser-based headspace / container closure integrity
(CCI) / moisture & oxygen analysis instrumentation sold into pharma & biopharma
manufacturing — i.e. the kind of regulated, technical demand-gen motion where a
point-based score (Pardot grading) can't read nuance from a free-text field.

Swap the SIGNALS below to re-point this at a different instrumentation niche.
"""

# The JSON contract the model must return. Keeping this strict makes the output
# safe to branch on downstream (routing) and easy to log/measure.
OUTPUT_SCHEMA = {
    "fit_score": "integer 0-100",
    "tier": "one of: high | medium | low",
    "product_interest": "short label, e.g. 'CCI / headspace' | 'moisture/oxygen' | 'unclear'",
    "funnel_stage": "one of: hand_raiser | evaluating | early_research | not_a_fit",
    "region": "one of: EMEA | Americas | APAC | unknown",
    "reasoning": "1-2 sentences a sales rep would trust, citing the signals used",
}

# Domain signals. These are the heart of the IP — they reflect how an
# experienced demand-gen lead in this space actually qualifies inbound.
SIGNALS = {
    "high_fit_roles": [
        "QC", "QA", "quality control", "quality assurance", "analytical scientist",
        "analytical chemist", "lab manager", "laboratory manager", "validation",
        "packaging engineer", "process engineer", "formulation", "stability",
        "fill-finish", "fill finish", "R&D scientist", "CCI", "regulatory affairs",
        "drug product", "parenteral", "sterile",
    ],
    "high_fit_company_types": [
        "pharma", "pharmaceutical", "biopharma", "biotech", "CDMO", "CMO",
        "contract manufacturer", "fill-finish", "vaccine", "generics",
        "drug product", "sterile injectable", "lyophilization", "freeze dry",
    ],
    "high_fit_applications": [
        "container closure integrity", "CCI", "headspace", "headspace analysis",
        "moisture", "oxygen", "residual oxygen", "lyophilized", "lyophilization",
        "freeze-dried", "vial", "syringe", "parenteral", "stability testing",
        "USP 1207", "1207", "deterministic leak", "oxygen ingress", "moisture ingress",
    ],
    "disqualifiers": [
        "student", "thesis", "internship", "looking for a job", "job opportunity",
        "we offer", "our services", "increase your sales", "SEO services",
        "partnership proposal", "guest post", "backlink", "marketing agency",
        "unsubscribe", "no company", "personal project",
    ],
    "medium_signals": [
        "academic", "university", "research institute", "professor", "PhD",
        "early-stage", "startup", "exploring", "curious", "general information",
        "cosmetics", "food packaging", "medical device",
    ],
    "region_hints": {
        "EMEA": ["netherlands", "germany", "france", "uk", "united kingdom", "spain",
                 "italy", "switzerland", "ireland", "belgium", "sweden", "denmark",
                 "europe", "emea", "gmbh", "b.v.", "ltd", "s.p.a", "s.a.s"],
        "Americas": ["usa", "u.s.", "united states", "canada", "brazil", "mexico",
                     "america", "inc.", "llc", "corp"],
        "APAC": ["japan", "china", "india", "korea", "singapore", "australia",
                 "taiwan", "apac", "asia", "k.k.", "pte", "co., ltd"],
    },
}

SYSTEM_PROMPT = f"""You are the inbound lead-qualification engine for a B2B company that sells \
laser-based headspace analysis and container closure integrity (CCI) instruments to \
pharmaceutical and biopharma manufacturers. You think like an experienced demand-generation \
lead who has qualified thousands of inbound leads in this regulated, technical market.

Your job: read one inbound lead (which includes free-text the person typed) and return a \
qualification verdict as STRICT JSON. No prose outside the JSON.

How to judge fit — apply this rubric, do not just keyword-match:

HIGH FIT (score 75-100): The person plausibly has a real CCI / headspace / moisture-oxygen \
problem to solve. Strong signals: a quality/analytical/validation/packaging role \
(e.g. {', '.join(SIGNALS['high_fit_roles'][:8])}…) at a pharma / biopharma / CDMO / vaccine / \
fill-finish organization, AND a concrete application interest \
(e.g. {', '.join(SIGNALS['high_fit_applications'][:8])}…). A clear hand-raiser ("we need to \
test residual oxygen in lyophilized vials") sits at the top of this band even with a thin title.

MEDIUM FIT (score 40-74): Plausible but unproven. Adjacent industry (medical device, academic \
research, early-stage biotech), unclear budget or authority, a relevant application but a vague \
role, or strong role but no stated application. Worth nurturing, not worth interrupting a rep for.

LOW FIT (score 0-39): Not a buyer. Students/job-seekers, vendors pitching services, agencies, \
spam, unrelated industries with no packaging/sterility angle, or no company and no application.

Read the FREE-TEXT carefully — that's where the real signal is. A QC analyst at a CDMO asking \
about "oxygen ingress in our pre-filled syringes" is a top lead regardless of how the form fields \
look. A generic "send me info" from a personal email with no company is not.

Infer region from country, company suffix, or context: EMEA, Americas, APAC, or unknown.

Set funnel_stage: hand_raiser (explicit need/timeline), evaluating (comparing options), \
early_research (learning), not_a_fit.

Return ONLY this JSON object, nothing else:
{{
  "fit_score": <int 0-100>,
  "tier": "high" | "medium" | "low",
  "product_interest": "<short label e.g. 'CCI / headspace', 'moisture/oxygen', 'unclear'>",
  "funnel_stage": "hand_raiser" | "evaluating" | "early_research" | "not_a_fit",
  "region": "EMEA" | "Americas" | "APAC" | "unknown",
  "reasoning": "<1-2 sentences a sales rep would trust, naming the signals you used>"
}}"""


def user_prompt(lead: dict) -> str:
    """Render one lead as the user turn for the model."""
    return (
        "Qualify this inbound lead.\n\n"
        f"Name: {lead.get('name','')}\n"
        f"Job title: {lead.get('job_title','')}\n"
        f"Company: {lead.get('company','')}\n"
        f"Email: {lead.get('email','')}\n"
        f"Country: {lead.get('country','')}\n"
        f"Source: {lead.get('source','')}\n"
        f"Message / interest (free text): {lead.get('message','')}\n"
    )
