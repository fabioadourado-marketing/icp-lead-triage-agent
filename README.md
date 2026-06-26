# ICP-aware inbound lead triage agent

An agentic demand-gen workflow that reads inbound leads, scores them against an ICP
rubric with Claude, and routes high-fit leads to sales with a drafted first touch.
Built on **n8n + Claude**, with a pure-Python reference pipeline you can run locally.

> Portfolio project demonstrating marketing-automation + analytics + agentic-AI
> ("marketing engineer") skills. All data is synthetic — no real CRM records.

![architecture](docs/architecture.svg)

## Quickstart

```bash
pip install -r requirements.txt          # only needed for the Claude path

# Runs end-to-end. Uses Claude if ANTHROPIC_API_KEY is set, else an offline heuristic.
python run_pipeline.py --offline --n 80

open output/dashboard.html               # the readout
open output/drafts.md                    # first-touch drafts for high-fit leads
```

To use the real Claude scoring path:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
python run_pipeline.py --n 80            # now leads are scored by Claude
```

## What each piece does

| File | Role |
|---|---|
| `src/icp_rubric.py` | **The core.** ICP scoring rubric + JSON contract. The domain IP. |
| `src/generate_leads.py` | Synthetic inbound generator (high / medium / junk mix). |
| `src/score_leads.py` | Scorer — Claude path + offline heuristic fallback. |
| `src/route_leads.py` | Score → action + regional owner. |
| `src/draft_email.py` | First-touch email for high-fit leads (Claude + template). |
| `src/dashboard.py` | Self-contained HTML readout (no server, no libs). |
| `run_pipeline.py` | Runs all five steps. |
| `n8n/workflow.json` | Importable n8n workflow mirroring the pipeline. |
| `CASE_STUDY.md` | One-page write-up for reviewers. |

## How the two scoring engines relate

The **Claude path** is the product: it reads free-text and applies the rubric the way a
human SDR would, returning a reasoning trail. The **offline heuristic** is a transparent
keyword approximation so the pipeline runs with no API key — used for CI, screenshots, and
the committed sample data. It is clearly labeled in every output (`engine` field) and is
not a substitute for the model.

## Deploying the n8n version

Import `n8n/workflow.json`, paste the `SYSTEM_PROMPT` from `src/icp_rubric.py` into the
Claude (HTTP Request) node, wire your Slack + Google Sheets credentials, and set
`ANTHROPIC_API_KEY` in the n8n environment. The Python pipeline and the n8n workflow
implement the same logic — the Python version is the readable reference.

## Notes

- Synthetic data only; regenerate any time with `python -m src.generate_leads`.
- Dashboard time-savings are *modeled* with stated assumptions, not observed metrics.
- Built to be re-pointed at a different instrumentation niche by editing the `SIGNALS`
  and `SYSTEM_PROMPT` in `src/icp_rubric.py`.
