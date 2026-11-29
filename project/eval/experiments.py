"""Evaluate runs, tune v2 fusion weights on dev JDs, and run ablations (docs/final_plan.md §7).

  python -m eval.experiments evaluate [--qrels labeling/final/qrels.csv]
  python -m eval.experiments tune      # dev = JD2, JD3 ; writes configs/weights.json
  python -m eval.experiments ablate    # uses configs/weights.json, reports every JD

Unjudged candidates count as non-relevant; judged@10 is reported so readers can see coverage.
After tuning, label the tuned system's unjudged top-30 (build_pools + annotate) and re-evaluate.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.metrics import evaluate  # noqa: E402
from hiresense.pipeline import DEFAULT_WEIGHTS, FEATURES, WEIGHTS_FILE  # noqa: E402

RUNS = ROOT / "eval" / "runs"
FEATS = ROOT / "eval" / "features"
RES = ROOT / "eval" / "results"
DEV, TEST = ["JD2", "JD3"], ["JD1", "JD4"]
METRICS = ["ndcg@10", "ndcg@50", "map@100", "p@10", "mrr", "judged@10"]


def load_qrels(path: Path) -> dict[str, dict[str, int]]:
    q: dict[str, dict[str, int]] = {}
    for r in csv.DictReader(open(path)):
        q.setdefault(r["jd"], {})[r["candidate_id"]] = int(r["grade"])
    return q


def ranked_from_run(p: Path) -> list[str]:
    return [r["candidate_id"] for r in csv.DictReader(open(p))]


def ranked_from_features(npz, w: dict[str, float], use_integrity: bool = True, k: int = 1000) -> list[str]:
    F, ids, mult = npz["F"], npz["ids"], npz["mult"]
    wv = np.array([w.get(f, 0.0) for f in FEATURES], dtype=np.float32)
    s = F @ wv
    if use_integrity:
        s = s * mult
    order = np.lexsort((ids, -s))[:k]
    return [str(ids[i]) for i in order]


def table(rows: list[dict], title: str) -> str:
    out = [f"### {title}", "", "| system | jd | " + " | ".join(METRICS) + " |",
           "|---|---|" + "---|" * len(METRICS)]
    for r in rows:
        out.append(f"| {r['system']} | {r['jd']} | " + " | ".join(f"{r[m]:.3f}" for m in METRICS) + " |")
    return "\n".join(out)


def cmd_evaluate(qrels):
    rows = []
    for p in sorted(RUNS.glob("*__JD?.csv")):
        system, jd = p.stem.split("__")
        if jd not in qrels:
            continue
        rows.append({"system": system, "jd": jd, **evaluate(ranked_from_run(p), qrels[jd])})
    for split, jds in (("dev", DEV), ("test", TEST)):
        for system in sorted({r["system"] for r in rows}):
            sub = [r for r in rows if r["system"] == system and r["jd"] in jds]
            if len(sub) == len(jds):
                rows.append({"system": system, "jd": f"mean_{split}", **{m: float(np.mean([r[m] for r in sub]))
                                                                        for m in METRICS}})
    RES.mkdir(parents=True, exist_ok=True)
    with open(RES / "redrob_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["system", "jd"] + METRICS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    md = table(sorted(rows, key=lambda r: (r["jd"], -r["ndcg@10"])), "Redrob benchmark")
    (RES / "redrob_results.md").write_text(md)
    print(md)


def objective(npzs, qrels, jds, w):
    return float(np.mean([evaluate(ranked_from_features(npzs[j], w, k=100), qrels[j])["ndcg@10"] for j in jds]))


def cmd_tune(qrels, system="S5_v2", iters=400, seed=0):
    npzs = {j: np.load(FEATS / f"{system}__{j}.npz") for j in DEV + TEST}
    rng = np.random.default_rng(seed)
    best = dict(DEFAULT_WEIGHTS)
    best_s = objective(npzs, qrels, DEV, best)
    start_s = best_s
    # random-restart coordinate search on a coarse grid (few parameters -> low overfitting risk)
    grid = [-0.3, -0.2, -0.1, 0.0, 0.05, 0.1, 0.2, 0.3, 0.5]
    for it in range(iters):
        f = FEATURES[it % len(FEATURES)] if it < 4 * len(FEATURES) else FEATURES[rng.integers(len(FEATURES))]
        for v in grid:
            if f != "neg" and v < 0:
                continue
            cand = dict(best)
            cand[f] = v
            s = objective(npzs, qrels, DEV, cand)
            if s > best_s + 1e-6:
                best, best_s = cand, s
    test_default = objective(npzs, qrels, TEST, DEFAULT_WEIGHTS)
    test_tuned = objective(npzs, qrels, TEST, best)
    WEIGHTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    WEIGHTS_FILE.write_text(json.dumps({
        "weights": best, "tuned_on": DEV, "objective": "mean nDCG@10", "date": date.today().isoformat(),
        "dev_ndcg10_default": start_s, "dev_ndcg10_tuned": best_s,
        "test_ndcg10_default": test_default, "test_ndcg10_tuned": test_tuned}, indent=2))
    print(f"dev nDCG@10 {start_s:.3f} -> {best_s:.3f} | test (untouched) {test_default:.3f} -> {test_tuned:.3f}")
    print(json.dumps(best, indent=1))


def cmd_ablate(qrels, system="S5_v2"):
    w = json.loads(WEIGHTS_FILE.read_text())["weights"] if WEIGHTS_FILE.exists() else dict(DEFAULT_WEIGHTS)
    npzs = {j: np.load(FEATS / f"{system}__{j}.npz") for j in DEV + TEST}
    variants = {"full": (w, True), "- integrity": (w, False)}
    groups = {"- requirement coverage": ["cov_must", "cov_duty", "cov_nice", "cov_recent"],
              "- negative clauses": ["neg"], "- bm25": ["bm25"], "- skill evidence": ["skill_ev"],
              "- experience fit": ["exp_fit"], "- constraints": ["constraint"]}
    for name, fs in groups.items():
        variants[name] = ({k: (0.0 if k in fs else v) for k, v in w.items()}, True)
    rows = []
    for name, (wv, integ) in variants.items():
        for j in DEV + TEST:
            rows.append({"system": name, "jd": j, **evaluate(ranked_from_features(npzs[j], wv, integ), qrels[j])})
        for split, jds in (("dev", DEV), ("test", TEST)):
            sub = [r for r in rows if r["system"] == name and r["jd"] in jds]
            rows.append({"system": name, "jd": f"mean_{split}", **{m: float(np.mean([r[m] for r in sub]))
                                                                   for m in METRICS}})
    md = table([r for r in rows if r["jd"].startswith("mean")], "Ablations (v2, tuned weights)")
    (RES / "ablations.md").write_text(md)
    print(md)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["evaluate", "tune", "ablate"])
    ap.add_argument("--qrels", default=str(ROOT / "labeling" / "final" / "qrels.csv"))
    a = ap.parse_args()
    q = load_qrels(Path(a.qrels))
    {"evaluate": cmd_evaluate, "tune": cmd_tune, "ablate": cmd_ablate}[a.cmd](q)
