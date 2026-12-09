"""
benchmark/pr1/ranker.py - Intelligent Multi-Factor Candidate Ranking Engine.
Fuses semantic, lexical, experience, and fraud detection penalties.
"""

from __future__ import annotations
from typing import List, Dict, Any
import numpy as np

from benchmark.pr1.loader import build_candidate_text
from benchmark.pr1.matcher import SemanticMatcher, LexicalBM25Matcher
from benchmark.pr1.fraud_detector import inspect_candidate_authenticity


class CandidateRanker:
    """
    Ranks candidates against a Job Description by combining:
      - 40% Semantic Match (Sentence-BERT dense similarity)
      - 20% Lexical Match (BM25 keyword overlap)
      - 20% Experience Range Fit (YoE curve)
      - 20% Skill Trust & Depth (Proficiency & duration)
      - Multiplied by Fraud Authenticity Penalty (0.05 - 1.0)
    """
    def __init__(self, target_yoe_min: float = 5.0, target_yoe_max: float = 9.0):
        self.target_yoe_min = target_yoe_min
        self.target_yoe_max = target_yoe_max
        self.semantic_matcher = SemanticMatcher()
        self.lexical_matcher = LexicalBM25Matcher()

    def _calc_experience_score(self, yoe: float) -> float:
        """Gaussian/linear falloff if candidate YoE is outside target range."""
        if self.target_yoe_min <= yoe <= self.target_yoe_max:
            return 1.0
        elif yoe < self.target_yoe_min:
            diff = self.target_yoe_min - yoe
            return max(0.1, 1.0 - 0.25 * diff)
        else:
            diff = yoe - self.target_yoe_max
            return max(0.3, 1.0 - 0.15 * diff)

    def _calc_skill_depth_score(self, skills: List[Dict[str, Any]]) -> float:
        """Scores candidate skills based on declared proficiency and logged duration."""
        if not skills:
            return 0.1

        prof_map = {"expert": 1.0, "advanced": 0.8, "intermediate": 0.5, "beginner": 0.2}
        scores = []
        for s in skills[:15]:
            p_val = prof_map.get(str(s.get("proficiency", "")).lower(), 0.3)
            dur_val = min(1.0, s.get("duration_months", 0) / 36.0)  # max credit at 3 years
            scores.append(0.6 * p_val + 0.4 * dur_val)

        return float(np.mean(scores)) if scores else 0.2

    def rank_candidates(
        self,
        jd_text: str,
        candidates: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Main ranking pipeline.
        Returns a sorted list of candidate dictionaries with ranks, scores, and explanations.
        """
        N = len(candidates)
        if N == 0:
            return []

        # 1. Build text representations for all candidates
        candidate_texts = [build_candidate_text(c) for c in candidates]

        # 2. Semantic dense similarity
        semantic_scores = self.semantic_matcher.compute_similarity(jd_text, candidate_texts)

        # 3. BM25 lexical similarity
        lexical_scores = self.lexical_matcher.score(jd_text, candidate_texts)

        results = []

        for i, cand in enumerate(candidates):
            cid = cand.get("candidate_id", f"CAND_{i:04d}")
            profile = cand.get("profile", {})
            yoe = float(profile.get("years_of_experience", 0))
            skills = cand.get("skills", [])

            # Compute sub-scores
            sem_s = float(semantic_scores[i])
            lex_s = float(lexical_scores[i])
            exp_s = self._calc_experience_score(yoe)
            skl_s = self._calc_skill_depth_score(skills)

            # Fraud & Honeypot Check
            fraud_penalty, warnings = inspect_candidate_authenticity(cand)

            # Base weighted combination
            base_score = (0.40 * sem_s) + (0.20 * lex_s) + (0.20 * exp_s) + (0.20 * skl_s)

            # Final score after applying fraud penalty
            final_score = round(float(base_score * fraud_penalty), 4)

            # Generate Human-Readable Reasoning
            reasoning = self._build_reasoning(
                yoe=yoe,
                sem_score=sem_s,
                lex_score=lex_s,
                fraud_penalty=fraud_penalty,
                warnings=warnings
            )

            results.append({
                "candidate_id": cid,
                "name": profile.get("anonymized_name", cid),
                "current_title": profile.get("current_title", "N/A"),
                "yoe": yoe,
                "final_score": final_score,
                "semantic_score": round(sem_s, 3),
                "lexical_score": round(lex_s, 3),
                "fraud_penalty": fraud_penalty,
                "fraud_warnings": warnings,
                "reasoning": reasoning
            })

        # Sort by final_score descending (with candidate_id ascending for deterministic tie-break)
        results.sort(key=lambda x: (-x["final_score"], x["candidate_id"]))

        # Assign rank 1..N
        for r, item in enumerate(results, start=1):
            item["rank"] = r

        return results

    def _build_reasoning(
        self,
        yoe: float,
        sem_score: float,
        lex_score: float,
        fraud_penalty: float,
        warnings: List[str]
    ) -> str:
        """Compiles transparent, human-readable feedback for recruiters."""
        if fraud_penalty < 0.5:
            warning_text = "; ".join(warnings) if warnings else "Anomaly detected"
            return f"High risk / Suspicious profile flagged ({warning_text}). Match score penalized."

        fit_label = "Strong Match" if sem_score >= 0.6 else "Moderate Match" if sem_score >= 0.4 else "Low Alignment"
        yoe_desc = f"{yoe:.1f} YoE"
        reason = f"{fit_label} ({yoe_desc}). Semantic relevance: {sem_score*100:.0f}%, Keyword overlap: {lex_score*100:.0f}%."

        if warnings:
            reason += f" Note: {warnings[0]}"
        return reason
