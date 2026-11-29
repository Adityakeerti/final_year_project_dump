"""LLM annotation of pooled candidates against the frozen rubric (docs/final_plan.md §6.3).

Works with any OpenAI-compatible chat endpoint. Default = local llama-server (Qwen3.6-35B-A3B),
i.e. Annotator B. Resumable: already-labelled candidate_ids in the output file are skipped.

  python -m labeling.annotate --jd JD1 --annotator qwen
  python -m labeling.annotate --jd all --annotator qwen --limit 5     # quick test

Output: labeling/labels/<annotator>/<JD>.jsonl, one JSON object per candidate with fields
grade, must_haves_met, blockers, evidence_quotes, integrity_concern, rationale,
plus evidence_ok (every quote found verbatim in the card) and latency_s.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hiresense.data import redrob_pool  # noqa: E402
from labeling.cards import card  # noqa: E402

JDS = ROOT / "labeling" / "jds"
RUBRIC = ROOT / "labeling" / "rubrics" / "rubric.md"
POOLS = ROOT / "labeling" / "pools"
LABELS = ROOT / "labeling" / "labels"


def jd_text(jd: str) -> str:
    return next(JDS.glob(f"{jd}_*.md")).read_text(encoding="utf-8")


def system_prompt(jd: str) -> str:
    return (
        "You are a meticulous technical recruiter producing relevance labels for a research benchmark.\n"
        "Follow the rubric exactly. Be strict and consistent. Output a single JSON object and nothing else.\n\n"
        f"=== RUBRIC ===\n{RUBRIC.read_text(encoding='utf-8')}\n\n"
        f"=== JOB DESCRIPTION ({jd}) ===\n{jd_text(jd)}\n"
        f"Use the '{jd}' anchors from the rubric.\n"
        "Each evidence quote must be ONE contiguous span copied character-for-character from the card "
        "(max 25 words, no ellipses, no paraphrase).\n"
        "How to apply the rubric (clarifications of its existing meaning):\n"
        "1. FIRST check integrity: compare the claimed years of experience with the dated career history and the\n"
        "   stated job durations. If the card is internally impossible, grade 0 with integrity_concern true,\n"
        "   no matter how strong the rest of the card looks.\n"
        "2. Start from the JD anchor that matches the candidate's actual work, then apply the general rules.\n"
        "3. Every 'at most N' rule is a MAXIMUM, never a target: a candidate whose work matches the grade-0 anchor\n"
        "   (non-technical or unrelated work) stays at 0 even if a cap of 2 also applies.\n"
        "4. One-grade reductions (notice period, experience range) can take a grade down to 0."
    )


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def check_quotes(quotes, card_text: str) -> bool:
    if not quotes:
        return False
    c = _norm(card_text)
    for q in quotes:
        if not isinstance(q, str):
            return False
        # a quote may splice contiguous fragments with "..." - each fragment must be verbatim
        frags = [f.strip(" .,;:\"'()[]") for f in re.split(r"\.\.\.|…", _norm(q))]
        frags = [f for f in frags if len(f) >= 8]
        if not frags or not all(f in c for f in frags):
            return False
    return True


def parse_json(text: str) -> dict:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        raise ValueError("no JSON object in response")
    obj = json.loads(m.group(0))
    g = int(obj["grade"])
    if not 0 <= g <= 4:
        raise ValueError(f"grade out of range: {g}")
    obj["grade"] = g
    return obj


def call(endpoint: str, model: str, system: str, user: str, timeout: int = 600) -> str:
    body = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": 0.0,
        "max_tokens": 600,
        "cache_prompt": True,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(endpoint, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jd", default="all")
    ap.add_argument("--annotator", default="qwen")
    ap.add_argument("--endpoint", default="http://127.0.0.1:8080/v1/chat/completions")
    ap.add_argument("--model", default="local")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    by_id = {c.candidate_id: c for c in redrob_pool()}
    jds = ["JD1", "JD2", "JD3", "JD4"] if args.jd == "all" else args.jd.split(",")
    out_dir = LABELS / args.annotator
    out_dir.mkdir(parents=True, exist_ok=True)

    for jd in jds:
        ids = [r["candidate_id"] for r in csv.DictReader(open(POOLS / f"{jd}.csv"))]
        out = out_dir / f"{jd}.jsonl"
        done = set()
        if out.exists():
            done = {json.loads(l)["candidate_id"] for l in open(out) if l.strip()}
        todo = [i for i in ids if i not in done][: args.limit]
        sysmsg = system_prompt(jd)
        print(f"[{jd}] {len(done)} done, {len(todo)} to go", flush=True)
        for n, cid in enumerate(todo, 1):
            ctext = card(by_id[cid])
            user = ctext + "\n\nReturn the JSON object for this candidate."
            t = time.time()
            rec = {"candidate_id": cid, "jd": jd, "annotator": args.annotator}
            for attempt in range(3):
                try:
                    obj = parse_json(call(args.endpoint, args.model, sysmsg, user))
                    rec.update(obj)
                    rec["candidate_id"] = cid
                    rec["evidence_ok"] = check_quotes(obj.get("evidence_quotes"), ctext)
                    break
                except Exception as e:  # noqa: BLE001
                    rec["error"] = f"{type(e).__name__}: {e}"
            rec["latency_s"] = round(time.time() - t, 1)
            with open(out, "a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"  {n}/{len(todo)} {cid} grade={rec.get('grade')} ev={rec.get('evidence_ok')} "
                  f"{rec['latency_s']}s", flush=True)


if __name__ == "__main__":
    main()
