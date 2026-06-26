"""
run_pipeline.py
===============
Runs the whole agent end-to-end: generate -> score -> route -> draft -> dashboard.

  python run_pipeline.py                 # uses Claude if ANTHROPIC_API_KEY is set, else offline
  python run_pipeline.py --offline       # force the heuristic (no API key needed)
  python run_pipeline.py --n 120         # bigger synthetic batch

Outputs land in data/ and output/.
"""
import argparse
import subprocess
import sys

STEPS = [
    ("Generate synthetic leads", ["-m", "src.generate_leads"]),
    ("Score against ICP rubric", ["-m", "src.score_leads"]),
    ("Route + assign owners", ["-m", "src.route_leads"]),
    ("Draft first-touch (high fit)", ["-m", "src.draft_email"]),
    ("Build dashboard", ["-m", "src.dashboard"]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=80)
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    for i, (label, base) in enumerate(STEPS, 1):
        cmd = [sys.executable] + base
        if base[-1] == "src.generate_leads":
            cmd += ["--n", str(args.n)]
        if base[-1] == "src.score_leads" and args.offline:
            cmd += ["--offline"]
        print(f"\n[{i}/{len(STEPS)}] {label}")
        r = subprocess.run(cmd)
        if r.returncode != 0:
            sys.exit(f"Step failed: {label}")
    print("\nDone. Open output/dashboard.html and output/drafts.md")


if __name__ == "__main__":
    main()
