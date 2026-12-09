"""Hire Sense v2 engine.

    eng = Engine(candidates)                 # precompute (chunks, embeddings, BM25, integrity)
    result = eng.rank(jd_text, top_n=100)     # JobSpec -> features -> fusion -> explanations

Features per candidate (all ~[0,1]):
  cov_must     mean over must-have requirements of best similarity to any narrative chunk
  cov_duty     same for duty/responsibility sentences
  cov_nice     same for nice-to-have requirements
  cov_recent   must-have coverage using only the most recent job (+ summary)
  neg          best similarity to any "not a fit" sentence (expected to get a negative weight)
  bm25         lexical match of the JD requirement text, scaled by the query's max attainable score
  skill_ev     JD skills evidenced in job descriptions (1.0) vs only listed (<=0.3)
  exp_fit      experience-range fit;  constraint  location / notice / work-mode fit
score = (w . features) * integrity_multiplier ; weights from hiresense/data_files/weights.json (tuned on dev JDs)
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from hiresense.jd.parser import parse
from hiresense.jd.vocab import extract_skills
from hiresense.retrieval.bm25 import BM25Index, tokenize
from hiresense.retrieval.dense import DenseEncoder
from hiresense.schema import Candidate, JobSpec
from hiresense.scoring import integrity, structured
from hiresense.text import chunks, full_text

FEATURES = ["cov_must", "cov_duty", "cov_nice", "cov_recent", "neg", "bm25", "skill_ev", "exp_fit", "constraint"]
WEIGHTS_FILE = Path(__file__).resolve().parent / "data_files" / "weights.json"
DEFAULT_WEIGHTS = {"cov_must": 0.35, "cov_duty": 0.10, "cov_nice": 0.05, "cov_recent": 0.10, "neg": -0.10,
                   "bm25": 0.10, "skill_ev": 0.10, "exp_fit": 0.10, "constraint": 0.10}


def load_weights() -> dict[str, float]:
    if WEIGHTS_FILE.exists():
        return json.loads(WEIGHTS_FILE.read_text())["weights"]
    return dict(DEFAULT_WEIGHTS)


@dataclass
class Ranked:
    spec: JobSpec
    ids: list[str]
    scores: np.ndarray
    features: np.ndarray            # (n, len(FEATURES))
    multipliers: np.ndarray
    rows: list[dict] = field(default_factory=list)   # top-N with explanations


class Engine:
    def __init__(self, candidates: list[Candidate], model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
                 include_titles: bool = True, max_chunks: int = 8):
        self.cands = candidates
        self.ids = [c.candidate_id for c in candidates]
        self.enc = DenseEncoder(model_name)
        n = len(candidates)

        # ---- chunks -> unique-text table + (n, max_chunks) index arrays ----
        uid: dict[str, int] = {}
        texts: list[str] = []
        self.narr_idx = np.full((n, max_chunks), -1, dtype=np.int64)    # summary + jobs
        self.recent_idx = np.full((n, 2), -1, dtype=np.int64)          # summary + most recent job
        self.cand_chunks: list[list] = []
        for i, c in enumerate(candidates):
            chs = chunks(c, include_titles)
            self.cand_chunks.append(chs)
            narr = [ch for ch in chs if ch.kind in ("summary", "job")][:max_chunks]
            for k, ch in enumerate(narr):
                j = uid.setdefault(ch.text, len(uid))
                if j == len(texts):
                    texts.append(ch.text)
                self.narr_idx[i, k] = j
            summ = [ch for ch in narr if ch.kind == "summary"]
            jobs = [ch for ch in narr if ch.kind == "job"]
            rec = [x for x in (summ[:1] + jobs[:1])]
            for k, ch in enumerate(rec):
                self.recent_idx[i, k] = uid[ch.text]
        self.chunk_texts = texts
        self.E = self.enc.encode(texts, kind="passage")             # (u, d)
        self.enc.save()

        # ---- lexical index, skills used in described jobs, integrity ----
        self.bm25 = BM25Index([tokenize(full_text(c, include_titles)) for c in candidates])
        desc_cache: dict[str, list[str]] = {}
        self.described: list[set[str]] = []
        for c in candidates:
            s: set[str] = set()
            for e in c.experiences:
                if e.description:
                    if e.description not in desc_cache:
                        desc_cache[e.description] = extract_skills(e.description)
                    s.update(desc_cache[e.description])
            if c.summary:
                if c.summary not in desc_cache:
                    desc_cache[c.summary] = extract_skills(c.summary)
                s.update(desc_cache[c.summary])
            self.described.append(s)
        self.flags = [integrity.check(c) for c in candidates]
        self.mult = np.array([integrity.multiplier(f) for f in self.flags], dtype=np.float32)

    # ------------------------------------------------------------------ features
    def _coverage(self, R: np.ndarray, idx: np.ndarray) -> np.ndarray:
        """(n, m): for each candidate and requirement, best similarity over the candidate's chunks."""
        if R.shape[0] == 0:
            return np.zeros((len(self.cands), 0), dtype=np.float32)
        S = np.clip(self.E @ R.T, 0.0, 1.0)                     # (u, m)
        S = np.vstack([S, np.zeros((1, S.shape[1]), dtype=S.dtype)])   # row -1 -> 0
        return S[idx].max(axis=1)                                # (n, k, m) -> (n, m)

    def features(self, spec: JobSpec) -> np.ndarray:
        n = len(self.cands)
        F = np.zeros((n, len(FEATURES)), dtype=np.float32)
        groups = {k: [r.text for r in spec.requirements if r.kind == k] for k in ("must", "duty", "nice", "not")}
        cov = {}
        for k, txts in groups.items():
            R = self.enc.encode(txts, kind="query") if txts else np.zeros((0, self.E.shape[1]), dtype=np.float32)
            cov[k] = (self._coverage(R, self.narr_idx), R)
        self.enc.save()
        mean = lambda a: a.mean(axis=1) if a.shape[1] else np.zeros(n, dtype=np.float32)  # noqa: E731
        F[:, 0] = mean(cov["must"][0]) if groups["must"] else mean(cov["duty"][0])
        F[:, 1] = mean(cov["duty"][0])
        F[:, 2] = mean(cov["nice"][0])
        Rm = cov["must"][1] if groups["must"] else cov["duty"][1]
        F[:, 3] = mean(self._coverage(Rm, self.recent_idx))
        F[:, 4] = cov["not"][0].max(axis=1) if groups["not"] else 0.0
        q = tokenize(" ".join(r.text for r in spec.requirements if r.kind in ("must", "duty", "nice")))
        raw = self.bm25.score(q)
        qv = self.bm25.query_vector(q)
        max_attainable = float(qv.sum() * (self.bm25.k1 + 1)) or 1.0
        F[:, 5] = np.clip(raw / max_attainable * 4.0, 0.0, 1.0)   # x4: a doc rarely contains every query term
        for i, c in enumerate(self.cands):
            F[i, 6] = structured.skill_evidence(c, spec, self.described[i])
            F[i, 7] = structured.experience_fit(c, spec)
            F[i, 8] = structured.constraint_fit(c, spec)
        self._last_cov = cov
        return F

    # ------------------------------------------------------------------ ranking
    def rank(self, jd_text: str, top_n: int = 100, weights: dict | None = None,
             explain: bool = True) -> Ranked:
        spec = parse(jd_text)
        F = self.features(spec)
        w = weights or load_weights()
        wv = np.array([w.get(f, 0.0) for f in FEATURES], dtype=np.float32)
        scores = (F @ wv) * self.mult
        order = np.lexsort((np.array(self.ids), -scores))
        res = Ranked(spec, self.ids, scores, F, self.mult)
        if explain:
            res.rows = [self._row(int(i), r + 1, spec, F, scores) for r, i in enumerate(order[:top_n])]
        else:
            res.rows = [{"candidate_id": self.ids[i], "rank": r + 1, "score": float(scores[i])}
                        for r, i in enumerate(order[:top_n])]
        return res

    # ------------------------------------------------------------------ explanations
    def _best_evidence(self, i: int, req_text: str, req_vec: np.ndarray) -> tuple[str, str] | None:
        best, best_s = None, -1.0
        for ch in self.cand_chunks[i]:
            if ch.kind not in ("summary", "job"):
                continue
            s = float(self.enc.encode([ch.text])[0] @ req_vec)   # cached passage embedding
            if s > best_s:
                best, best_s = ch, s
        if best is None:
            return None
        rq = set(tokenize(req_text))
        sents = re.split(r"(?<=[.!?])\s+", best.text.split(": ", 1)[-1])
        sent = max(sents, key=lambda s: len(rq & set(tokenize(s))))
        words = sent.split()
        snippet = " ".join(words[:22]) + ("…" if len(words) > 22 else "")
        where = ""
        if best.kind == "job":
            e = self.cands[i].experiences[best.job_index]
            where = f"{e.title} at {e.company}" if e.title else e.company
        else:
            where = "profile summary"
        return snippet, where

    def _row(self, i: int, rank: int, spec: JobSpec, F: np.ndarray, scores: np.ndarray) -> dict:
        c = self.cands[i]
        must = [r for r in spec.requirements if r.kind == "must"] or [r for r in spec.requirements if r.kind == "duty"]
        cov_m, Rm = self._last_cov["must"] if spec.requirements and any(r.kind == "must" for r in spec.requirements) \
            else self._last_cov["duty"]
        covered, missing = [], []
        if len(must):
            col_best = cov_m.max(axis=0)
            for k, r in enumerate(must):
                ok = cov_m[i, k] >= max(0.35, 0.85 * col_best[k])
                (covered if ok else missing).append((k, r))
        parts = []
        # tone comes from evidence, not from rank position (a weak pool must not produce "strong" labels)
        frac = len(covered) / max(1, len(must))
        zone = ("Strong match" if frac >= 0.6 else "Good fit" if frac >= 0.4 else
                "Partial fit" if frac >= 0.2 else "Weak fit")
        yrs = structured.candidate_years(c)
        head = f"{zone}: {c.current_title or c.headline or 'candidate'}"
        if yrs is not None:
            head += f", {yrs:.1f} yrs"
        parts.append(head + f"; meets {len(covered)}/{len(must)} key requirements.")
        if covered:
            k, r = max(covered, key=lambda kr: cov_m[i, kr[0]])
            ev = self._best_evidence(i, r.text, Rm[k])
            if ev:
                parts.append(f"Evidence ({ev[1]}): \"{ev[0]}\"")
        if missing:
            short = [" ".join(r.text.split()[:7]).rstrip(" .,;:—-(") for _, r in missing[:2]]
            parts.append("Gaps: " + "; ".join(short) + ".")
        concerns = [f.message for f in self.flags[i]]
        if F[i, 7] < 1.0 and yrs is not None and (spec.yoe_min or spec.yoe_max):
            concerns.append(f"experience outside the {spec.yoe_min:g}-{(spec.yoe_max or spec.yoe_min + 6):g} yr range")
        s = c.signals
        if spec.notice_max_days and s.notice_period_days and s.notice_period_days > spec.notice_max_days:
            concerns.append(f"notice period {s.notice_period_days} days")
        if spec.locations and F[i, 8] < 0.6:
            concerns.append(f"based in {c.location or c.country}"
                            + ("" if s.willing_to_relocate else ", not open to relocation"))
        if concerns:
            parts.append("Concerns: " + "; ".join(concerns) + ".")
        return {
            "candidate_id": c.candidate_id, "rank": rank, "score": round(float(scores[i]), 4),
            "name": c.current_title, "years": None if yrs is None else round(yrs, 1),
            "location": f"{c.location}, {c.country}".strip(", "),
            "integrity_flags": [f.code for f in self.flags[i]],
            **{f: round(float(F[i, k]), 3) for k, f in enumerate(FEATURES)},
            "explanation": " ".join(parts),
            "availability": availability(c),
            "fit": zone, "requirements_met": len(covered), "requirements_total": len(must),
            "gaps": [r.text for _, r in missing],
        }


def availability(c: Candidate) -> str:
    """Shown separately from relevance (docs/final_plan.md §3.4)."""
    s = c.signals
    bits = []
    if s.last_active and c.reference_date:
        days = (c.reference_date - s.last_active).days
        bits.append(f"active {days}d ago")
    if s.response_rate is not None:
        bits.append(f"replies to {s.response_rate:.0%} of recruiters")
    if s.notice_period_days is not None:
        bits.append(f"notice {s.notice_period_days}d")
    return ", ".join(bits) if bits else "unknown"
