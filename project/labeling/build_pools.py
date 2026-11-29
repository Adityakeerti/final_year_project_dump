"""Build annotation pools per JD (docs/final_plan.md §6.2).

Pool = union of top-30 from every available system run (eval/runs/*__JD.csv)
     + 50 random candidates from title families related to the JD
     + 30 fully random candidates.
Order is shuffled so annotators cannot infer system ranks.
Re-running after new runs exist only ADDS candidates (existing pool rows are kept), so
later systems (e.g., v2) are labelled incrementally.

Usage: python -m labeling.build_pools [--depth 30]
"""

from __future__ import annotations

import argparse
import csv
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hiresense.data import redrob_pool  # noqa: E402

RUNS = ROOT / "eval" / "runs"
POOLS = ROOT / "labeling" / "pools"

ML = {"ML Engineer", "AI Research Engineer", "Data Scientist", "Senior Software Engineer (ML)",
      "Computer Vision Engineer", "Junior ML Engineer", "AI Specialist", "Recommendation Systems Engineer",
      "Machine Learning Engineer", "Applied ML Engineer", "Search Engineer", "AI Engineer",
      "Senior Data Scientist", "NLP Engineer", "Senior NLP Engineer", "Senior Machine Learning Engineer",
      "Staff Machine Learning Engineer", "Senior AI Engineer"}
FAMILIES = {
    "JD1": ML,
    "JD2": {"Data Engineer", "Senior Data Engineer", "Analytics Engineer", "Data Analyst", "Backend Engineer",
            "Senior Software Engineer"},
    "JD3": {"Backend Engineer", "Software Engineer", "Senior Software Engineer", "Full Stack Developer",
            "Java Developer", ".NET Developer"},
    "JD4": {"Data Scientist", "Senior Data Scientist", "ML Engineer", "Junior ML Engineer", "AI Specialist",
            "Data Analyst", "Analytics Engineer"},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--depth", type=int, default=30)
    args = ap.parse_args()
    pool = redrob_pool()
    POOLS.mkdir(parents=True, exist_ok=True)
    for jd, fam in FAMILIES.items():
        path = POOLS / f"{jd}.csv"
        existing = []
        if path.exists():
            existing = [r["candidate_id"] for r in csv.DictReader(open(path))]
        seen = set(existing)
        new: list[tuple[str, str]] = []

        def add(cid, why):
            if cid not in seen:
                seen.add(cid)
                new.append((cid, why))

        for run in sorted(RUNS.glob(f"*__{jd}.csv")):
            system = run.stem.split("__")[0]
            if system.startswith("S0"):
                continue
            for r in list(csv.DictReader(open(run)))[: args.depth]:
                add(r["candidate_id"], f"top{args.depth}:{system}")
        if not existing:   # random strata only on first build, fixed seed
            rng = random.Random(int(jd[2:]) * 104729)
            fam_ids = [c.candidate_id for c in pool if c.current_title in fam]
            for cid in rng.sample(fam_ids, min(50, len(fam_ids))):
                add(cid, "random:family")
            for cid in rng.sample([c.candidate_id for c in pool], 30):
                add(cid, "random:all")
        random.Random(len(existing) + 7).shuffle(new)
        mode = "a" if existing else "w"
        with open(path, mode, newline="") as f:
            w = csv.writer(f)
            if not existing:
                w.writerow(["candidate_id", "reason"])
            w.writerows(new)
        print(f"{jd}: {len(existing)} existing + {len(new)} new = {len(existing) + len(new)}")


if __name__ == "__main__":
    main()
