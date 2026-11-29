"""dataset2 (Kaggle structured résumés) benchmark — real résumés, automatic labels.

Relevance = the résumé headline belongs to the JD's job family (binary, stored as grade 3).
To prevent label leakage the headline AND all job titles are removed from the text every system sees
(benchmark question: "can you find the right people from their skills/abilities evidence?").
Corpus = 17,938 de-duplicated résumés. Headlines that match no family (e.g. "job seeker") stay in the
corpus as non-relevant.

  python -m eval.kaggle_bench            -> eval/results/kaggle_bench.csv
"""

from __future__ import annotations

import csv
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.metrics import evaluate  # noqa: E402
from hiresense.data import kaggle_pool  # noqa: E402
from hiresense.pipeline import DEFAULT_WEIGHTS, Engine  # noqa: E402
from hiresense.retrieval.bm25 import BM25Index, tokenize  # noqa: E402
from hiresense.text import full_text  # noqa: E402

JD_DIR = ROOT / "labeling" / "jds_kaggle"
OUT = ROOT / "eval" / "results"

FAMILY_RULES = [   # order matters: first match wins
    ("security_analyst", r"secur|cyber"),
    ("dba", r"database admin|\bdba\b|database administrator"),
    ("network_admin", r"network (admin|engineer)"),
    ("project_manager", r"project (manager|coordinator)|program manager"),
    ("sysadmin", r"system(s)? (admin|engineer)"),
    ("java_dev", r"\bjava\b|j2ee|\bspring\b"),
    ("python_dev", r"python|django"),
    ("frontend_dev", r"front\s*-?\s*end|\bui developer|web developer|react|angular"),
]


def family(headline: str) -> str | None:
    h = re.sub(r"\s+", " ", headline.lower())
    for fam, pat in FAMILY_RULES:
        if re.search(pat, h):
            return fam
    return None


def families_all(headline: str) -> set[str]:
    """Multi-family labels: a headline naming two roles ("Network Administrator + Systems Administrator")
    belongs to both. Added 2026-11-26 after failure analysis of the sysadmin JD (disclosed; reported
    alongside the strict single-family labels, applied identically to every system)."""
    h = re.sub(r"\s+", " ", headline.lower())
    return {fam for fam, pat in FAMILY_RULES if re.search(pat, h)}


def main():
    cands, stats = kaggle_pool()
    ids = [c.candidate_id for c in cands]
    fams = [family(c.headline) for c in cands]
    jds = {p.stem: p.read_text() for p in sorted(JD_DIR.glob("*.md"))}
    qrels = {jd: {cid: 3 for cid, f in zip(ids, fams) if f == jd} for jd in jds}
    multi = [families_all(c.headline) for c in cands]
    qrels_multi = {jd: {cid: 3 for cid, fs in zip(ids, multi) if jd in fs} for jd in jds}
    print({jd: len(q) for jd, q in qrels.items()}, flush=True)
    texts = [full_text(c, include_titles=False) for c in cands]
    runs: dict[str, dict[str, list[str]]] = {}

    def topk(scores: np.ndarray, k: int = 200) -> list[str]:
        order = np.lexsort((np.array(ids), -scores))[:k]
        return [ids[i] for i in order]

    # S1 BM25 full JD
    bm = BM25Index([tokenize(t) for t in texts])
    runs["S1_bm25_fulljd"] = {jd: topk(bm.score(tokenize(t))) for jd, t in jds.items()}

    # S2 dense full JD vs full candidate text (single vector each, truncated by the model)
    from hiresense.retrieval.dense import DenseEncoder
    enc = DenseEncoder("sentence-transformers/all-MiniLM-L6-v2")
    t0 = time.time()
    D = enc.encode([t[:1500] for t in texts])
    enc.save()
    print(f"[S2] encoded in {time.time()-t0:.0f}s", flush=True)
    runs["S2_dense_fulljd"] = {jd: topk(D @ enc.encode([t])[0]) for jd, t in jds.items()}

    # v2 engine, titles removed
    eng = Engine(cands, include_titles=False)
    runs["S5_v2_default"] = {}
    for jd, t in jds.items():
        res = eng.rank(t, top_n=10, weights=DEFAULT_WEIGHTS, explain=False)
        runs["S5_v2_default"][jd] = topk(res.scores)

    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for labels, Q in (("strict", qrels), ("multi", qrels_multi)):
        for system, by_jd in runs.items():
            for jd, ranked in by_jd.items():
                m = evaluate(ranked, Q[jd])
                rows.append({"labels": labels, "system": system, "jd": jd, "n_relevant": len(Q[jd]),
                             **{k: round(v, 4) for k, v in m.items()}})
    with open(OUT / "kaggle_bench.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for labels in ("strict", "multi"):
        print(f"\n[{labels} labels] {'system':<18} " + " ".join(f"{k:>8}" for k in ["ndcg@10", "p@10", "mrr", "map@100"]))
        for system in runs:
            sub = [r for r in rows if r["system"] == system and r["labels"] == labels]
            print(f"{'':16}{system:<18} " + " ".join(f"{np.mean([r[k] for r in sub]):8.3f}"
                                                   for k in ["ndcg@10", "p@10", "mrr", "map@100"]))


if __name__ == "__main__":
    main()
