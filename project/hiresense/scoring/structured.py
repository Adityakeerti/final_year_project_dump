"""Structured fit features. Every feature returns a value in [0, 1]; constants are generic, never JD-specific.
Features the JD does not ask about return 1.0 (neutral), so they cannot change the ranking."""

from __future__ import annotations

from hiresense.jd.vocab import canonical
from hiresense.schema import Candidate, JobSpec
from hiresense.scoring.integrity import timeline_years

PROF = {"beginner": 0.25, "intermediate": 0.5, "advanced": 0.8, "expert": 1.0}


def listed_skill_trust(s) -> float:
    """Trust in a self-listed skill: proficiency x usage duration x assessment (if any)."""
    p = PROF.get((s.proficiency or "").lower(), 0.5)
    d = 0.5 if s.duration_months is None else min(1.0, (s.duration_months or 0) / 24.0)
    t = 0.5 * p + 0.5 * d
    if s.assessment_score is not None:
        t *= 0.5 + 0.5 * (s.assessment_score / 100.0)
    return t


def skill_evidence(c: Candidate, spec: JobSpec, described: set[str]) -> float:
    """Weighted share of JD skills the candidate shows. Using a skill in a described job = 1.0;
    only listing it = at most 0.3 (listed skills are weak, stuffable evidence)."""
    targets = [(s, 1.0) for s in spec.skills_must] + [(s, 0.5) for s in spec.skills_nice]
    if not targets:
        return 1.0
    listed = {}
    for s in c.skills:
        k = canonical(s.name)
        listed[k] = max(listed.get(k, 0.0), listed_skill_trust(s))
    num = den = 0.0
    for sk, w in targets:
        ev = 1.0 if sk in described else 0.3 * listed.get(sk, 0.0)
        num += w * ev
        den += w
    return num / den


def candidate_years(c: Candidate) -> float | None:
    tl = timeline_years(c)
    if tl is not None and c.years_experience is not None:
        return min(tl, c.years_experience) if c.years_experience - tl >= 3 else c.years_experience
    return c.years_experience if c.years_experience is not None else tl


def experience_fit(c: Candidate, spec: JobSpec) -> float:
    y = candidate_years(c)
    if y is None or (spec.yoe_min is None and spec.yoe_max is None):
        return 1.0
    lo = spec.yoe_min if spec.yoe_min is not None else 0.0
    hi = spec.yoe_max if spec.yoe_max is not None else lo + 6.0
    if lo <= y <= hi:
        return 1.0
    if y < lo:
        return max(0.0, 1.0 - 0.25 * (lo - y))
    return max(0.3, 1.0 - 0.1 * (y - hi))


def constraint_fit(c: Candidate, spec: JobSpec) -> float:
    vals = []
    s = c.signals
    if spec.locations:
        loc = f"{c.location} {c.country}".lower()
        cities = [l for l in spec.locations if l not in ("india", "usa", "uk", "canada", "germany", "singapore",
                                                         "uae", "australia", "united states", "united kingdom")]
        countries = [l for l in spec.locations if l not in cities] or ["india"]
        if not (c.location or c.country):
            vals.append(0.6)
        elif any(ci in loc for ci in cities):
            vals.append(1.0)
        elif any(co in loc for co in countries):
            vals.append(0.85 if (spec.relocation_ok and s.willing_to_relocate) or "remote" in spec.work_modes
                        else 0.7)
        else:
            vals.append(0.5 if s.willing_to_relocate else 0.15)
    if spec.notice_max_days is not None and s.notice_period_days is not None:
        over = s.notice_period_days - spec.notice_max_days
        vals.append(1.0 if over <= 0 else max(0.3, 1.0 - over / 90.0))
    if spec.work_modes and s.preferred_work_mode:
        pm = s.preferred_work_mode.lower()
        ok = pm == "flexible" or pm in spec.work_modes or (pm == "hybrid" and "onsite" in spec.work_modes)
        vals.append(1.0 if ok else 0.6)
    return sum(vals) / len(vals) if vals else 1.0
