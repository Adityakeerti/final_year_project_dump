"""Ranking metrics with graded relevance.

qrels: dict candidate_id -> grade (0-4). Unjudged candidates count as grade 0
(standard pooled-evaluation assumption; report the judged fraction alongside).
"""

from __future__ import annotations

import math
from typing import Sequence


def dcg(gains: Sequence[float]) -> float:
    return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gains))


def ndcg_at_k(ranked: Sequence[str], qrels: dict[str, int], k: int) -> float:
    gains = [qrels.get(c, 0) for c in ranked[:k]]
    ideal = sorted(qrels.values(), reverse=True)[:k]
    idcg = dcg(ideal)
    return dcg(gains) / idcg if idcg > 0 else 0.0


def precision_at_k(ranked: Sequence[str], qrels: dict[str, int], k: int, rel: int = 3) -> float:
    return sum(1 for c in ranked[:k] if qrels.get(c, 0) >= rel) / k


def average_precision(ranked: Sequence[str], qrels: dict[str, int], rel: int = 3,
                      k: int | None = None) -> float:
    n_rel = sum(1 for g in qrels.values() if g >= rel)
    if n_rel == 0:
        return 0.0
    hits, total = 0, 0.0
    for i, c in enumerate(ranked[:k] if k else ranked):
        if qrels.get(c, 0) >= rel:
            hits += 1
            total += hits / (i + 1)
    return total / n_rel


def mrr(ranked: Sequence[str], qrels: dict[str, int], rel: int = 3) -> float:
    for i, c in enumerate(ranked):
        if qrels.get(c, 0) >= rel:
            return 1.0 / (i + 1)
    return 0.0


def judged_at_k(ranked: Sequence[str], qrels: dict[str, int], k: int) -> float:
    return sum(1 for c in ranked[:k] if c in qrels) / k


def evaluate(ranked: Sequence[str], qrels: dict[str, int], rel: int = 3) -> dict[str, float]:
    return {
        "ndcg@10": ndcg_at_k(ranked, qrels, 10),
        "ndcg@50": ndcg_at_k(ranked, qrels, 50),
        "map@100": average_precision(ranked, qrels, rel, k=100),
        "p@10": precision_at_k(ranked, qrels, 10, rel),
        "mrr": mrr(ranked, qrels, rel),
        "judged@10": judged_at_k(ranked, qrels, 10),
    }
