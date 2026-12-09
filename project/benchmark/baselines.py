"""Baseline systems S0-S4 on the synthetic pool (docs/final_plan.md §7.2).

Writes benchmark/runs/<system>__<JD>.csv (candidate_id, rank, score), top 1000 per JD.

  S0 random        seeded random order
  S1 bm25_fulljd   BM25 over all candidate text, whole JD as query
  S2 dense_fulljd  PR-1's dense component alone (PR-1 text builder + all-MiniLM-L6-v2, whole JD)
  S3 pr1           PR-1 pipeline as-is (benchmark/pr1/ranker.py logic; semantic part reuses S2 embeddings)
  S4 oldrepo       saved hackathon submission ranks and scores (JD1 only, top 100)

Usage: python -m benchmark.baselines [--systems S0,S1,...]
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

from benchmark.jobs import load_jds
from hiresense.data import CACHE, SYNTHETIC_JSONL, synthetic_pool
from hiresense.retrieval.bm25 import BM25Index, tokenize

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
TOPN = 1000

def write_run(system: str, jd: str, ids: list[str], scores: np.ndarray):
    RUNS.mkdir(parents=True, exist_ok=True)
    order = np.lexsort((np.array(ids), -scores))[:TOPN]   # score desc, id asc tie-break
    with open(RUNS / f"{system}__{jd}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["candidate_id", "rank", "score"])
        for r, i in enumerate(order, 1):
            w.writerow([ids[i], r, f"{scores[i]:.6f}"])


def full_text(c) -> str:
    parts = [c.current_title, c.headline, c.summary]
    for e in c.experiences:
        parts += [e.title, e.company, e.description]
    parts += c.skill_names()
    return " ".join(p for p in parts if p)


def pr1_texts() -> list[str]:
    from benchmark.pr1.loader import build_candidate_text
    with open(SYNTHETIC_JSONL, encoding="utf-8") as f:
        return [build_candidate_text(json.loads(line)) for line in f if line.strip()]


def pr1_embeddings(texts: list[str]) -> np.ndarray:
    p = CACHE / "emb_pr1text_minilm.npy"
    if p.exists():
        return np.load(p)
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")
    t = time.time()
    e = m.encode(texts, batch_size=128, normalize_embeddings=True, show_progress_bar=True,
                 convert_to_numpy=True).astype(np.float16)
    print(f"[S2] encoded {len(texts)} in {time.time()-t:.0f}s")
    np.save(p, e)
    return e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", default="S0,S1,S2,S3,S4")
    args = ap.parse_args()
    systems = set(args.systems.split(","))
    if "S4" in systems:
        archived_run = RUNS / "S4_oldrepo__JD1.csv"
        if not archived_run.is_file():
            ap.error(f"the saved S4 submission run is missing: {archived_run}")
        print(f"[S4] using saved submission run {archived_run.relative_to(ROOT)}")
    if not systems.intersection({"S0", "S1", "S2", "S3"}):
        return

    jds = load_jds()
    pool = synthetic_pool()
    ids = [c.candidate_id for c in pool]

    if "S0" in systems:
        for jd in jds:
            rng = np.random.default_rng(int(jd[2:]) * 7919)
            write_run("S0_random", jd, ids, rng.random(len(ids)).astype(np.float32))

    if "S1" in systems:
        t = time.time()
        idx = BM25Index([tokenize(full_text(c)) for c in pool])
        print(f"[S1] index built in {time.time()-t:.0f}s, vocab {len(idx.vocab)}")
        for jd, text in jds.items():
            write_run("S1_bm25_fulljd", jd, ids, idx.score(tokenize(text)))

    if "S2" in systems or "S3" in systems:
        texts = pr1_texts()
        emb = pr1_embeddings(texts).astype(np.float32)
        from sentence_transformers import SentenceTransformer
        m = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")
        sem = {jd: np.clip(emb @ m.encode([t], normalize_embeddings=True)[0], 0, 1) for jd, t in jds.items()}
        if "S2" in systems:
            for jd in jds:
                write_run("S2_dense_fulljd", jd, ids, sem[jd])

    if "S3" in systems:
        # PR-1 as-is: same weights, same hardcoded 5-9 YoE target, same fraud rules, same
        # pure-Python BM25 fallback it actually ran with (rank_bm25 was not installed).
        from benchmark.pr1.matcher import LexicalBM25Matcher
        from benchmark.pr1.fraud_detector import inspect_candidate_authenticity
        from benchmark.pr1.ranker import CandidateRanker
        raws = [json.loads(line) for line in open(SYNTHETIC_JSONL, encoding="utf-8") if line.strip()]
        rk = CandidateRanker.__new__(CandidateRanker)
        rk.target_yoe_min, rk.target_yoe_max = 5.0, 9.0
        exp_s = np.array([rk._calc_experience_score(float(r["profile"].get("years_of_experience", 0))) for r in raws])
        skl_s = np.array([rk._calc_skill_depth_score(r.get("skills", [])) for r in raws])
        pen = np.array([inspect_candidate_authenticity(r)[0] for r in raws])
        lex_m = LexicalBM25Matcher()
        for jd, text in jds.items():
            t = time.time()
            lex = lex_m.score(text, texts)
            final = np.round((0.40 * sem[jd] + 0.20 * lex + 0.20 * exp_s + 0.20 * skl_s) * pen, 4)
            write_run("S3_pr1", jd, ids, final.astype(np.float32))
            print(f"[S3] {jd} done in {time.time()-t:.0f}s")

if __name__ == "__main__":
    main()
