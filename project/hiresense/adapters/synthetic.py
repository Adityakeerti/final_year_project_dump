"""Adapter: Synthetic challenge candidates (.json array or .jsonl) -> Candidate."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Iterator, Optional

from hiresense.schema import Candidate, Education, Experience, Signals, Skill

# The synthetic snapshot has no explicit "today"; the latest last_active_date in the
# 100K pool is used as the reference date (computed once, see reference_date()).
DEFAULT_REFERENCE_DATE = date(2026, 6, 1)


def _d(s: Optional[str]) -> Optional[date]:
    if not s:
        return None
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        return None


def from_record(r: dict, reference_date: date = DEFAULT_REFERENCE_DATE) -> Candidate:
    p = r.get("profile", {}) or {}
    sig = r.get("redrob_signals", {}) or {}  # Original dataset field name.
    assessments = {k.lower(): v for k, v in (sig.get("skill_assessment_scores") or {}).items()}

    exps = [
        Experience(
            title=j.get("title") or "",
            company=j.get("company") or "",
            description=j.get("description") or "",
            start=_d(j.get("start_date")),
            end=_d(j.get("end_date")),
            is_current=bool(j.get("is_current")),
            duration_months=j.get("duration_months"),
            industry=j.get("industry") or "",
            company_size=j.get("company_size") or "",
        )
        for j in r.get("career_history", []) or []
    ]
    skills = [
        Skill(
            name=s.get("name") or "",
            proficiency=(s.get("proficiency") or None),
            duration_months=s.get("duration_months"),
            endorsements=s.get("endorsements"),
            assessment_score=assessments.get((s.get("name") or "").lower()),
        )
        for s in r.get("skills", []) or []
    ]
    edu = [
        Education(
            institution=e.get("institution") or "",
            degree=e.get("degree") or "",
            field_of_study=e.get("field_of_study") or "",
            start_year=e.get("start_year"),
            end_year=e.get("end_year"),
            tier=e.get("tier"),
        )
        for e in r.get("education", []) or []
    ]
    signals = Signals(
        last_active=_d(sig.get("last_active_date")),
        open_to_work=sig.get("open_to_work_flag"),
        response_rate=sig.get("recruiter_response_rate"),
        avg_response_hours=sig.get("avg_response_time_hours"),
        interview_completion_rate=sig.get("interview_completion_rate"),
        offer_acceptance_rate=sig.get("offer_acceptance_rate"),
        notice_period_days=sig.get("notice_period_days"),
        preferred_work_mode=sig.get("preferred_work_mode"),
        willing_to_relocate=sig.get("willing_to_relocate"),
        github_activity=sig.get("github_activity_score"),
        verified_email=sig.get("verified_email"),
        verified_phone=sig.get("verified_phone"),
    )
    return Candidate(
        candidate_id=r["candidate_id"],
        source="synthetic",
        headline=p.get("headline") or "",
        current_title=p.get("current_title") or "",
        summary=p.get("summary") or "",
        location=p.get("location") or "",
        country=p.get("country") or "",
        years_experience=p.get("years_of_experience"),
        experiences=exps,
        skills=skills,
        education=edu,
        signals=signals,
        reference_date=reference_date,
    )


def iter_raw(path: str | Path, limit: Optional[int] = None) -> Iterator[dict]:
    path = Path(path)
    if path.suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        for i, r in enumerate(data if isinstance(data, list) else [data]):
            if limit is not None and i >= limit:
                return
            yield r
        return
    with open(path, encoding="utf-8") as f:
        n = 0
        for line in f:
            line = line.strip()
            if not line:
                continue
            if limit is not None and n >= limit:
                return
            n += 1
            yield json.loads(line)


def load(path: str | Path, limit: Optional[int] = None,
         reference_date: date = DEFAULT_REFERENCE_DATE) -> list[Candidate]:
    return [from_record(r, reference_date) for r in iter_raw(path, limit)]
