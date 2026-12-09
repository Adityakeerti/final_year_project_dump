"""Prepare / collect Annotator-A (Claude) batches.

  python -m benchmark.labeling.claude_batches prepare [--size 40]
      -> labeling/claude_batches/<JD>_b<NN>.md  (JD id + candidate cards only; no system ranks/scores)
  python -m benchmark.labeling.claude_batches collect [--annotator claude|claude_b]
      -> validates labeling/claude_batches/out/*.jsonl, checks evidence quotes, appends to
         labeling/labels/claude/<JD>.jsonl (skips ids already present)

Any capable model can act as Annotator A by reading a batch file + labeling/rubrics/rubric.md +
labeling/jds/<JD>_*.md and writing one JSON line per candidate to claude_batches/out/<batch>.jsonl.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

from hiresense.data import synthetic_pool  # noqa: E402
from benchmark.labeling.annotate import check_quotes  # noqa: E402
from benchmark.labeling.cards import card  # noqa: E402

POOLS = ROOT / "labeling" / "pools"
BATCH = ROOT / "labeling" / "claude_batches"
LABELS = ROOT / "labeling" / "labels" / "claude"   # overridden by --annotator
JDS = ["JD1", "JD2", "JD3", "JD4"]


def labelled(jd: str) -> set[str]:
    p = LABELS / f"{jd}.jsonl"
    return {json.loads(l)["candidate_id"] for l in open(p) if l.strip()} if p.exists() else set()


def pending_in_batches() -> set[tuple[str, str]]:
    out = set()
    for b in BATCH.glob("JD*_b*.md"):
        jd = b.stem.split("_")[0]
        for line in open(b):
            if line.startswith("CANDIDATE "):
                out.add((jd, line.split()[1]))
    return out


def prepare(size: int):
    by_id = {c.candidate_id: c for c in synthetic_pool()}
    BATCH.mkdir(parents=True, exist_ok=True)
    (BATCH / "out").mkdir(exist_ok=True)
    already = pending_in_batches()
    for jd in JDS:
        ids = [r["candidate_id"] for r in csv.DictReader(open(POOLS / f"{jd}.csv"))]
        todo = [i for i in ids if i not in labelled(jd) and (jd, i) not in already]
        start = len(list(BATCH.glob(f"{jd}_b*.md")))
        for k in range(0, len(todo), size):
            n = start + k // size
            part = todo[k:k + size]
            body = [f"# Annotation batch {jd}_b{n:02d} — {len(part)} candidates for {jd}", ""]
            for cid in part:
                body += [card(by_id[cid]), "", "---", ""]
            (BATCH / f"{jd}_b{n:02d}.md").write_text("\n".join(body))
        print(f"{jd}: {len(todo)} new items -> {(len(todo) + size - 1) // size} batches")


def collect(annotator: str = "claude"):
    global LABELS
    LABELS = ROOT / "labeling" / "labels" / annotator
    out_dir = BATCH / ("out" if annotator == "claude" else f"out_{annotator}")
    by_id = {c.candidate_id: c for c in synthetic_pool()}
    LABELS.mkdir(parents=True, exist_ok=True)
    for out in sorted(out_dir.glob("*.jsonl")):
        jd = out.stem.split("_")[0]
        have = labelled(jd)
        batch_ids = [l.split()[1] for l in open(BATCH / f"{out.stem}.md") if l.startswith("CANDIDATE ")]
        got, bad = 0, 0
        with open(LABELS / f"{jd}.jsonl", "a") as f:
            for line in open(out):
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                    g = int(r["grade"])
                    assert 0 <= g <= 4 and r["candidate_id"] in batch_ids
                except Exception:  # noqa: BLE001
                    bad += 1
                    continue
                if r["candidate_id"] in have:
                    continue
                r.update(jd=jd, annotator=annotator, grade=g,
                         evidence_ok=check_quotes(r.get("evidence_quotes"), card(by_id[r["candidate_id"]])))
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                have.add(r["candidate_id"])
                got += 1
        missing = [i for i in batch_ids if i not in have]
        print(f"{out.name}: +{got} labels, {bad} malformed, {len(missing)} still missing")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prepare", "collect"])
    ap.add_argument("--size", type=int, default=40)
    ap.add_argument("--annotator", default="claude", help="claude (A, Opus) or claude_b (B, Sonnet)")
    a = ap.parse_args()
    prepare(a.size) if a.cmd == "prepare" else collect(a.annotator)
