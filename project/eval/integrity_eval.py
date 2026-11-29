"""Integrity-check validation by synthetic corruption (docs/Phase 1 Final/final_plan.md §7.4).

Take clean Redrob profiles (no flags), inject ONE anomaly type at several strengths, and measure the detection
rate of the matching rule. Also reports the flag rate on the unmodified 100K pool.
Caveat (state in the report): the rules were designed for these patterns, so high recall at strong corruption is
expected by construction; the useful outputs are (a) implementation correctness, (b) where each threshold
stops catching subtle cases, (c) the false-positive base rate on real (unmodified) data.

  python -m eval.integrity_eval   -> eval/results/integrity_eval.csv + .md
"""

from __future__ import annotations

import copy
import csv
import random
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hiresense.data import redrob_pool  # noqa: E402
from hiresense.schema import Skill  # noqa: E402
from hiresense.scoring.integrity import check  # noqa: E402

OUT = ROOT / "eval" / "results"
N = 500


def corrupt(c, kind: str, strength: float, rng: random.Random):
    c = copy.deepcopy(c)
    if kind == "yoe_inflation":
        c.years_experience = (c.years_experience or 0) + strength           # + years claimed
    elif kind == "duration_mismatch":
        e = c.experiences[0]
        e.duration_months = (e.duration_months or 0) + strength            # + months stated
    elif kind == "zero_month_expert":
        k = int(strength)
        for s in c.skills[:k]:
            s.proficiency, s.duration_months = "expert", 0
        while sum(1 for s in c.skills if s.proficiency == "expert" and s.duration_months == 0) < k:
            c.skills.append(Skill(name=f"Injected{rng.randint(0, 10**6)}", proficiency="expert", duration_months=0))
    elif kind == "assessment_contradiction":
        k = int(strength)
        for s in c.skills[:k]:
            s.proficiency, s.assessment_score = "expert", 20.0
        while sum(1 for s in c.skills if s.proficiency == "expert" and (s.assessment_score or 100) < 35) < k:
            c.skills.append(Skill(name=f"Injected{rng.randint(0, 10**6)}", proficiency="expert",
                                  duration_months=24, assessment_score=20.0))
    elif kind == "impossible_dates":
        e = c.experiences[-1]
        if e.start:
            e.end, e.is_current = e.start - timedelta(days=int(strength)), False
    return c


EXPERIMENTS = {
    "yoe_inflation": [2, 3, 4, 6],              # threshold: >= 3 years
    "duration_mismatch": [4, 8, 12, 24],        # threshold: > 6 months
    "zero_month_expert": [2, 3, 5],             # threshold: >= 3 skills
    "assessment_contradiction": [2, 3, 5],      # threshold: >= 3 skills
    "impossible_dates": [30, 365],              # end before start by N days
}


def main():
    pool = redrob_pool()
    flagged = [c for c in pool if check(c)]
    rng = random.Random(42)
    clean = [c for c in pool if not check(c) and c.experiences and c.experiences[0].start]
    sample = rng.sample(clean, N)
    rows = []
    for kind, strengths in EXPERIMENTS.items():
        for st in strengths:
            hits = 0
            for c in sample:
                flags = check(corrupt(c, kind, st, rng))
                hits += any(f.code == kind for f in flags)
            rows.append({"anomaly": kind, "strength": st, "n": N, "detected": hits, "recall": round(hits / N, 3)})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "integrity_eval.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    md = ["### Integrity validation (synthetic corruption of 500 clean profiles per setting)", "",
          f"Flag rate on the unmodified 100K pool: {len(flagged)} / {len(pool)} = {len(flagged)/len(pool):.3%} "
          "(dataset README states ~80 planted honeypots).", "",
          "| Anomaly | Strength | Detected | Recall |", "|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['anomaly']} | {r['strength']} | {r['detected']}/{r['n']} | {r['recall']:.1%} |")
    (OUT / "integrity_eval.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
