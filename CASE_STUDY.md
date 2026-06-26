# Case study — ICP-aware inbound lead triage agent

**One line:** an agentic workflow that reads messy inbound leads, scores them against
an ICP rubric the way an experienced SDR would, and routes the high-fit ones to sales
with a drafted first touch — built on n8n + Claude.

![architecture](docs/architecture.svg)

## The problem

In regulated B2B (scientific instrumentation, pharma), inbound arrives uneven and
unqualified: contact forms, webinar sign-ups, content downloads. Point-based scoring
(e.g. Pardot grading) can't read nuance from free-text — it can't tell that *"QC analyst
at a CDMO asking about oxygen ingress in pre-filled syringes"* is a top lead while
*"send me info"* from a personal address is not. So humans triage, speed-to-lead slips,
and routing across EMEA / Americas / APAC is brittle.

## The approach

Treat qualification as a judgment task and give that judgment to an LLM, governed by a
rubric that encodes domain knowledge. The pipeline is five steps:

1. **Capture** — a lead enters (webhook / form).
2. **Enrich** — n8n appends industry, size, region.
3. **Score** — Claude applies the ICP rubric and returns strict JSON: `fit_score`,
   `tier`, `product_interest`, `funnel_stage`, `region`, and a one-line `reasoning`.
4. **Route** — high → rep alert + drafted first-touch email; medium → nurture;
   low → suppress + log.
5. **Measure** — every decision is logged to a dashboard (throughput, fit mix,
   routing accuracy, modeled speed-to-lead).

The defensible core is the rubric in [`src/icp_rubric.py`](src/icp_rubric.py) — the
encoded definition of a good lead for this market. That's the part that turns a generic
"AI lead scorer" into something that triages like a domain expert.

## Results (sample run, 80 synthetic leads)

| Metric | Result |
|---|---|
| Leads processed in one run | 80 |
| High-fit leads routed to sales | 32 |
| Routing accuracy vs. hand-labeled ground truth | 95% |
| Modeled triage time | ~8h manual → minutes automated |

Figures are from a synthetic dataset with a built-in ground-truth label, so accuracy is
measurable rather than asserted. Time savings are explicitly *modeled* (stated
assumptions in [`src/dashboard.py`](src/dashboard.py)), not claimed as observed.

## Honesty notes (and what I'd change for production)

- **Synthetic data only.** No real CRM records are used — by design. The methodology is
  the asset, and it's portable across employers.
- **Two engines.** The product is the Claude path. An offline keyword heuristic ships as
  a fallback so the pipeline runs with no API key (for CI and this repo's sample data);
  it approximates the rubric, it isn't the rubric.
- **For production I'd add:** a human-in-the-loop review queue for medium leads, an
  eval set to track rubric drift over time, confidence-based deferral (let the model say
  "I'm not sure — send to manual"), write-back to the real CRM instead of a sheet, and
  PII handling appropriate to the region.

## Why it matters commercially

This is leverage, not headcount: a demand-gen function that scales inbound qualification
without adding SDRs, with consistent, auditable routing logic and a reasoning trail sales
actually trusts.
