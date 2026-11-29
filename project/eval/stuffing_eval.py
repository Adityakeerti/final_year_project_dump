"""Keyword-stuffing robustness (docs/Phase 1 Final/final_plan.md §7.3).

For each JD take up to 100 candidates labelled grade 0 (not relevant) in the final qrels, append every skill the
JD parser extracted (must + nice) to their skills list as "expert, 36 months", and re-rank the whole 100K pool.
Report each system's median rank of these candidates before vs after and how many entered the top 100.
A robust system should barely move them (their described work did not change).

Systems: S1 BM25 (whole JD), S3 PR-1 pipeline, S5 v2 (weights from configs/weights.json if present).
  python -m eval.stuffing_eval [--qrels labeling/final/qrels.csv]
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.baselines import load_jds  # noqa: E402
from hiresense.data import REDROB_JSONL, redrob_pool  # noqa: E402
from hiresense.jd.parser import parse  # noqa: E402
from hiresense.pipeline import Engine, load_weights  # noqa: E402
from hiresense.retrieval.bm25 import BM25Index, tokenize  # noqa: E402
from hiresense.schema import Skill  # noqa: E402
from hiresense.text import full_text  # noqa: E402

OUT = ROOT / "eval" / "results"


def ranks_of(scores: np.ndarray, ids: list[str], targets: list[str]) -> list[int]:
    order = np.lexsort((np.array(ids), -scores))
    pos = np.empty(len(ids), dtype=np.int64)
    pos[order] = np.arange(1, len(ids) + 1)
    idx = {c: i for i, c in enumerate(ids)}
    return [int(pos[idx[t]]) for t in targets]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--qrels", default=str(ROOT / "labeling" / "final" / "qrels.csv"))
    args = ap.parse_args()
    q = {}
    for r in csv.DictReader(open(args.qrels)):
        q.setdefault(r["jd"], {})[r["candidate_id"]] = int(r["grade"])
    pool = redrob_pool()
    ids = [c.candidate_id for c in pool]
    pos = {c: i for i, c in enumerate(ids)}
    raws = [json.loads(l) for l in open(REDROB_JSONL, encoding="utf-8") if l.strip()]
    w = load_weights()
    rows = []
    for jd, text in load_jds().items():
        spec = parse(text)
        skills = list(dict.fromkeys(spec.skills_must + spec.skills_nice))
        zero = sorted(c for c, g in q.get(jd, {}).items() if g == 0)
        targets = random.Random(int(jd[2:])).sample(zero, min(100, len(zero)))
        stuffed = list(pool)
        stuffed_raw = list(raws)
        for t in targets:
            i = pos[t]
            c = copy.deepcopy(pool[i])
            c.skills = c.skills + [Skill(name=s, proficiency="expert", duration_months=36, endorsements=20)
                                   for s in skills]
            stuffed[i] = c
            r = copy.deepcopy(raws[i])
            r["skills"] = r.get("skills", []) + [{"name": s, "proficiency": "expert", "duration_months": 36,
                                                  "endorsements": 20} for s in skills]
            stuffed_raw[i] = r
        results = {}
        # S1 BM25
        for tag, P in (("before", pool), ("after", stuffed)):
            idx = BM25Index([tokenize(full_text(c)) for c in P])
            results[("S1_bm25_fulljd", tag)] = ranks_of(idx.score(tokenize(text)), ids, targets)
        # S3 PR-1 (its own text builder, dense + pure-python BM25, hardcoded YoE, its fraud rules)
        from sentence_transformers import SentenceTransformer
        from src.fraud_detector import inspect_candidate_authenticity
        from src.loader import build_candidate_text
        from src.matcher import LexicalBM25Matcher
        from src.ranker import CandidateRanker
        m = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")
        base_emb = np.load(ROOT / "dataset" / "cache" / "emb_pr1text_minilm.npy").astype(np.float32)
        jd_vec = m.encode([text], normalize_embeddings=True)[0]
        rk = CandidateRanker.__new__(CandidateRanker)
        rk.target_yoe_min, rk.target_yoe_max = 5.0, 9.0
        for tag, R in (("before", raws), ("after", stuffed_raw)):
            texts = [build_candidate_text(r) for r in R]
            emb = base_emb.copy()
            if tag == "after":
                tidx = [pos[t] for t in targets]
                emb[tidx] = m.encode([texts[i] for i in tidx], normalize_embeddings=True)
            sem = np.clip(emb @ jd_vec, 0, 1)
            lex = LexicalBM25Matcher().score(text, texts)
            exp_s = np.array([rk._calc_experience_score(float(r["profile"].get("years_of_experience", 0))) for r in R])
            skl_s = np.array([rk._calc_skill_depth_score(r.get("skills", [])) for r in R])
            pen = np.array([inspect_candidate_authenticity(r)[0] for r in R])
            s = np.round((0.4 * sem + 0.2 * lex + 0.2 * exp_s + 0.2 * skl_s) * pen, 4)
            results[("S3_pr1", tag)] = ranks_of(s, ids, targets)
        # S5 v2
        for tag, P in (("before", pool), ("after", stuffed)):
            res = Engine(P).rank(text, top_n=1, weights=w, explain=False)
            results[("S5_v2", tag)] = ranks_of(res.scores, ids, targets)
        for system in ("S1_bm25_fulljd", "S3_pr1", "S5_v2"):
            b, a = np.array(results[(system, "before")]), np.array(results[(system, "after")])
            rows.append({"jd": jd, "system": system, "n": len(targets),
                         "median_rank_before": int(np.median(b)), "median_rank_after": int(np.median(a)),
                         "in_top100_before": int((b <= 100).sum()), "in_top100_after": int((a <= 100).sum())})
            print(rows[-1], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "stuffing_eval.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    md = ["### Keyword-stuffing robustness (all JD skills appended to 100 irrelevant profiles per JD; 100K pool)", "",
          "| JD | System | Median rank before → after | In top-100 before → after |", "|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['jd']} | {r['system']} | {r['median_rank_before']:,} → {r['median_rank_after']:,} | "
                  f"{r['in_top100_before']} → {r['in_top100_after']} |")
    (OUT / "stuffing_eval.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
