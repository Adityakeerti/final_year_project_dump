"""Merge Annotator A (Claude Opus) and B (Claude Sonnet) labels, build the human review queue, and
(once human labels exist) write the final qrels + agreement report. docs/final_plan.md §6.3.

  python -m benchmark.labeling.merge queue     # -> labeling/review/queue.csv
  python -m benchmark.labeling.merge final     # -> labeling/final/qrels.csv + labeling/final/agreement.md

Review queue rules (per JD):
  adjudicate : |A-B| >= 2, or one >= 3 and the other <= 2, or integrity flags disagree,
               or either label failed (error / evidence quotes not verbatim) — reviewer SEES both LLM labels
  audit      : 25 random items where A and B agreed — reviewer is BLIND (measures LLM label accuracy)
Final grade = human grade if reviewed, else min(A, B) (conservative).
"""

from __future__ import annotations

import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = ROOT / "labeling" / "labels"
REVIEW = ROOT / "labeling" / "review"
FINAL = ROOT / "labeling" / "final"
HUMAN = REVIEW / "human_labels.csv"
JDS = ["JD1", "JD2", "JD3", "JD4"]
# A = Claude Opus 5.5 agents, B = Claude Sonnet 5.5 agents (independent; replaced the local Qwen pilot on
# 2026-11-26 because Qwen was too slow and misapplied rubric caps — see docs/Phase 1 Final/final_plan.md)
A_NAME, B_NAME = "claude", "claude_b"


def load(annotator: str, jd: str) -> dict[str, dict]:
    p = LABELS / annotator / f"{jd}.jsonl"
    if not p.exists():
        return {}
    out = {}
    for line in open(p):
        if line.strip():
            r = json.loads(line)
            out[r["candidate_id"]] = r   # last write wins (re-labels)
    return out


def ok(r: dict | None) -> bool:
    return bool(r) and "grade" in r and not r.get("error") and r.get("evidence_ok", False)


def weighted_kappa(a: list[int], b: list[int], k: int = 5) -> float:
    """Quadratic-weighted Cohen's kappa."""
    n = len(a)
    if n == 0:
        return float("nan")
    O = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        O[x][y] += 1
    ra = [sum(O[i]) for i in range(k)]
    rb = [sum(O[i][j] for i in range(k)) for j in range(k)]
    num = den = 0.0
    for i in range(k):
        for j in range(k):
            w = (i - j) ** 2 / (k - 1) ** 2
            num += w * O[i][j]
            den += w * ra[i] * rb[j] / n
    return 1 - num / den if den else 1.0


def queue():
    REVIEW.mkdir(parents=True, exist_ok=True)
    rows = []
    for jd in JDS:
        A, B = load(A_NAME, jd), load(B_NAME, jd)
        ids = sorted(set(A) | set(B))
        agreed = []
        for cid in ids:
            a, b = A.get(cid), B.get(cid)
            if not (a and b):
                continue   # wait until both annotators are done
            reasons = []
            if not ok(a) or not ok(b):
                reasons.append("label_unverified")
            ga, gb = a.get("grade"), b.get("grade")
            if ga is not None and gb is not None:
                if abs(ga - gb) >= 2:
                    reasons.append("grade_gap>=2")
                if (ga >= 3) != (gb >= 3):
                    reasons.append("relevance_line")
            if bool(a.get("integrity_concern")) != bool(b.get("integrity_concern")):
                reasons.append("integrity_disagree")
            if reasons:
                rows.append({"jd": jd, "candidate_id": cid, "mode": "adjudicate", "reasons": ";".join(reasons)})
            else:
                agreed.append(cid)
        rng = random.Random(int(jd[2:]) * 31337)
        for cid in rng.sample(agreed, min(25, len(agreed))):
            rows.append({"jd": jd, "candidate_id": cid, "mode": "audit", "reasons": "random_agreed"})
    rng = random.Random(1)
    rng.shuffle(rows)
    with open(REVIEW / "queue.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["jd", "candidate_id", "mode", "reasons"])
        w.writeheader()
        w.writerows(rows)
    c = Counter((r["jd"], r["mode"]) for r in rows)
    print(f"queue: {len(rows)} items")
    for k in sorted(c):
        print(f"  {k[0]} {k[1]}: {c[k]}")


def final():
    """Final label priority: human (if any) > LLM adjudicator > min(A, B).
    The blind 'audit' items give a third independent label used to estimate consensus reliability."""
    FINAL.mkdir(parents=True, exist_ok=True)
    human, adj, adj_mode = {}, {}, {}
    if HUMAN.exists():
        for r in csv.DictReader(open(HUMAN)):
            human[(r["jd"], r["candidate_id"])] = int(r["grade"])
    ADJ = REVIEW / "adjudicator_labels.csv"
    if ADJ.exists():
        for r in csv.DictReader(open(ADJ)):
            adj[(r["jd"], r["candidate_id"])] = int(r["grade"])
            adj_mode[(r["jd"], r["candidate_id"])] = r["mode"]
    report = ["# Annotation agreement report", "",
              "Labels: Annotator A = Claude Opus 5.5 agents, Annotator B = Claude Sonnet 5.5 agents, "
              "adjudicator = independent Claude Opus 5.5 agents (team could not do human review; LLM-only labels, "
              "disclosed). Final = human > adjudicator > min(A, B).", ""]
    qrows = []
    for jd in JDS:
        A, B = load(A_NAME, jd), load(B_NAME, jd)
        both = [c for c in A if c in B and "grade" in A[c] and "grade" in B[c]]
        ga = [A[c]["grade"] for c in both]
        gb = [B[c]["grade"] for c in both]
        report.append(f"## {jd}")
        report.append(f"- items with both LLM labels: {len(both)}")
        report.append(f"- κw(A, B) = {weighted_kappa(ga, gb):.3f}; exact agreement "
                      f"{sum(x == y for x, y in zip(ga, gb)) / max(1, len(both)):.2%}")
        aud = [c for c in both if adj_mode.get((jd, c)) == "audit"]
        if aud:
            g_adj = [adj[(jd, c)] for c in aud]
            g_min = [min(A[c]["grade"], B[c]["grade"]) for c in aud]
            report.append(f"- blind audit ({len(aud)} agreed items re-graded by the adjudicator without seeing A/B): "
                          f"κw(adjudicator, A/B consensus) = {weighted_kappa(g_adj, g_min):.3f}; exact "
                          f"{sum(x == y for x, y in zip(g_adj, g_min)) / len(aud):.0%}; within 1 grade "
                          f"{sum(abs(x - y) <= 1 for x, y in zip(g_adj, g_min)) / len(aud):.0%}")
        n_adj = sum(1 for c in both if adj_mode.get((jd, c)) == "adjudicate")
        report.append(f"- disagreements resolved by adjudicator: {n_adj}")
        for c in both:
            k = (jd, c)
            if k in human:
                g, src = human[k], "human"
            elif adj_mode.get(k) == "adjudicate":
                g, src = adj[k], "llm_adjudicator"
            else:
                g, src = min(A[c]["grade"], B[c]["grade"]), "llm_consensus_min"
            qrows.append({"jd": jd, "candidate_id": c, "grade": g, "source": src})
        dist = Counter(r["grade"] for r in qrows if r["jd"] == jd)
        report.append(f"- final grade distribution: {dict(sorted(dist.items()))}")
        report.append("")
    with open(FINAL / "qrels.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["jd", "candidate_id", "grade", "source"])
        w.writeheader()
        w.writerows(qrows)
    (FINAL / "agreement.md").write_text("\n".join(report))
    print("\n".join(report))


if __name__ == "__main__":
    {"queue": queue, "final": final}[sys.argv[1] if len(sys.argv) > 1 else "queue"]()
