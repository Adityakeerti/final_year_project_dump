"""Build LLM-adjudicator packets from labeling/review/queue.csv and collect the results.

The team could not do the human review (exam period), so an independent Claude Opus adjudicator replaces it
(disclosed in the report as LLM-only labelling):
  * adjudicate items: adjudicator sees the card, JD, rubric, adjudication notes AND both annotators' labels
  * audit items:      adjudicator labels BLIND (no A/B labels shown) -> third independent label for reliability

  python -m benchmark.labeling.adjudication_packets prepare   -> labeling/review/packets/<JD>.md
  python -m benchmark.labeling.adjudication_packets collect   -> labeling/review/adjudicator_labels.csv
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

from hiresense.data import synthetic_pool  # noqa: E402
from benchmark.labeling.annotate import check_quotes  # noqa: E402
from benchmark.labeling.cards import card  # noqa: E402
from benchmark.labeling.merge import A_NAME, B_NAME, REVIEW, load  # noqa: E402

PACKETS = REVIEW / "packets"
OUT = REVIEW / "adjudicator_out"
ADJ = REVIEW / "adjudicator_labels.csv"


def _fmt(name: str, r: dict) -> str:
    q = " | ".join(r.get("evidence_quotes") or [])
    return (f"  {name}: grade {r.get('grade')}, integrity_concern {r.get('integrity_concern')}\n"
            f"    rationale: {r.get('rationale')}\n    quotes: {q}")


def prepare():
    by_id = {c.candidate_id: c for c in synthetic_pool()}
    queue = list(csv.DictReader(open(REVIEW / "queue.csv")))
    PACKETS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for jd in sorted({q["jd"] for q in queue}):
        A, B = load(A_NAME, jd), load(B_NAME, jd)
        items = [q for q in queue if q["jd"] == jd]
        body = [f"# Adjudication packet {jd} — {len(items)} items", ""]
        for q in items:
            cid = q["candidate_id"]
            body.append(f"## ITEM {cid} — mode: {q['mode']}")
            if q["mode"] == "adjudicate":
                body += [f"Why it needs adjudication: {q['reasons']}", "Annotator labels (hints only):",
                         _fmt("Annotator A", A.get(cid, {})), _fmt("Annotator B", B.get(cid, {}))]
            else:
                body.append("BLIND item: grade it yourself from the card (no annotator labels shown).")
            body += ["", card(by_id[cid]), "", "---", ""]
        (PACKETS / f"{jd}.md").write_text("\n".join(body))
        print(f"{jd}: {len(items)} items -> {PACKETS / (jd + '.md')}")


def collect():
    by_id = {c.candidate_id: c for c in synthetic_pool()}
    queue = {(q["jd"], q["candidate_id"]): q for q in csv.DictReader(open(REVIEW / "queue.csv"))}
    rows = []
    for f in sorted(OUT.glob("JD*.jsonl")):
        jd = f.stem.split("_")[0]          # JD1.jsonl or JD1_r3.jsonl
        for line in open(f):
            if not line.strip():
                continue
            r = json.loads(line)
            key = (jd, r["candidate_id"])
            if key not in queue:
                continue
            g = int(r["grade"])
            assert 0 <= g <= 4
            rows.append({"jd": jd, "candidate_id": r["candidate_id"], "grade": g,
                         "integrity_concern": int(bool(r.get("integrity_concern"))),
                         "mode": queue[key]["mode"], "reviewer": "claude_opus_adjudicator",
                         "evidence_ok": int(check_quotes(r.get("evidence_quotes"), card(by_id[r["candidate_id"]]))),
                         "note": r.get("rationale", "")})
    with open(ADJ, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    missing = [k for k in queue if k not in {(r["jd"], r["candidate_id"]) for r in rows}]
    print(f"{len(rows)} adjudicator labels -> {ADJ}; {len(missing)} queue items missing")


if __name__ == "__main__":
    {"prepare": prepare, "collect": collect}[sys.argv[1]]()
