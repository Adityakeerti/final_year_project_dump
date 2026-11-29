"""Run the v2 engine on the Redrob pool for every benchmark JD.

Writes eval/runs/<system>__<JD>.csv (top 1000) and eval/features/<system>__<JD>.npz
(all candidates' features + integrity multipliers, used for weight tuning and ablations).

  python -m eval.run_v2 [--model sentence-transformers/all-MiniLM-L6-v2] [--name S5_v2] [--weights default|tuned]
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.baselines import load_jds  # noqa: E402
from hiresense.data import redrob_pool  # noqa: E402
from hiresense.pipeline import DEFAULT_WEIGHTS, FEATURES, Engine, load_weights  # noqa: E402

RUNS = ROOT / "eval" / "runs"
FEATS = ROOT / "eval" / "features"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sentence-transformers/all-MiniLM-L6-v2")
    ap.add_argument("--name", default="S5_v2")
    ap.add_argument("--weights", default="default", choices=["default", "tuned"])
    ap.add_argument("--explain-top", type=int, default=100)
    args = ap.parse_args()
    w = dict(DEFAULT_WEIGHTS) if args.weights == "default" else load_weights()

    t = time.time()
    eng = Engine(redrob_pool(), model_name=args.model)
    print(f"[v2] engine built in {time.time()-t:.0f}s ({len(eng.chunk_texts)} unique chunks)", flush=True)
    RUNS.mkdir(parents=True, exist_ok=True)
    FEATS.mkdir(parents=True, exist_ok=True)
    for jd, text in load_jds().items():
        t = time.time()
        res = eng.rank(text, top_n=args.explain_top, weights=w, explain=True)
        order = np.lexsort((np.array(res.ids), -res.scores))[:1000]
        with open(RUNS / f"{args.name}__{jd}.csv", "w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["candidate_id", "rank", "score"])
            for r, i in enumerate(order, 1):
                wr.writerow([res.ids[i], r, f"{res.scores[i]:.6f}"])
        with open(RUNS / f"{args.name}__{jd}_explained.csv", "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(res.rows[0].keys()))
            wr.writeheader()
            for row in res.rows:
                wr.writerow({**row, "integrity_flags": "|".join(row["integrity_flags"])})
        np.savez_compressed(FEATS / f"{args.name}__{jd}.npz", ids=np.array(res.ids), F=res.features,
                            mult=res.multipliers, features=np.array(FEATURES))
        print(f"[v2] {jd} ranked in {time.time()-t:.1f}s; top-3: "
              + ", ".join(f"{r['candidate_id']} {r['name']}" for r in res.rows[:3]), flush=True)


if __name__ == "__main__":
    main()
