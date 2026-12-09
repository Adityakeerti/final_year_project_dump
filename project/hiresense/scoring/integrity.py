"""Profile integrity (fraud / honeypot) checks. JD-independent; each rule returns evidence.

Rules and thresholds (docs/final_plan.md §5). On the synthetic 100K pool, rules 1-4 flag 74
candidates with almost no overlap between rule types (README states ~80 planted honeypots);
rules 5-6 never fire on the synthetic benchmark but are valid checks for real résumés.
Thresholds were chosen by inspecting anomaly distributions (unsupervised); detection quality is
measured separately with synthetic corruption (eval/integrity_eval.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from hiresense.schema import Candidate

ADV = ("expert", "advanced")


@dataclass
class Flag:
    code: str
    severity: int        # 1 = suspicious, 2 = near-impossible
    message: str


def _months(a: date, b: date) -> float:
    return (b.year - a.year) * 12 + (b.month - a.month) + (b.day - a.day) / 30.0


def timeline_years(c: Candidate) -> float | None:
    """Career length from the dated history (overlaps merged); falls back to stated durations."""
    ref = c.reference_date or date.today()
    spans = sorted((e.start, e.end or ref) for e in c.experiences if e.start)
    if spans:
        total, cur_s, cur_e = 0.0, *spans[0]
        for s, e in spans[1:]:
            if s <= cur_e:
                cur_e = max(cur_e, e)
            else:
                total += max(0.0, _months(cur_s, cur_e))
                cur_s, cur_e = s, e
        total += max(0.0, _months(cur_s, cur_e))
        return total / 12.0
    durs = [e.duration_months for e in c.experiences if e.duration_months is not None]
    return sum(durs) / 12.0 if durs else None


def check(c: Candidate) -> list[Flag]:
    flags: list[Flag] = []
    ref = c.reference_date or date.today()
    stated = [e.duration_months for e in c.experiences if e.duration_months is not None]
    tl = (sum(stated) / 12.0) if stated else timeline_years(c)

    # 1. claimed years of experience far beyond the documented career
    if c.years_experience is not None and tl is not None:
        gap = c.years_experience - tl
        if gap >= 3:
            flags.append(Flag("yoe_inflation", 2 if gap >= 5 else 1,
                              f"claims {c.years_experience:.1f} years but the career history covers {tl:.1f}"))

    # 2. stated job duration contradicts the job's own dates
    for e in c.experiences:
        if e.start and e.duration_months is not None:
            real = _months(e.start, e.end or ref)
            if abs(real - e.duration_months) > 6:
                flags.append(Flag("duration_mismatch", 2 if abs(real - e.duration_months) > 18 else 1,
                                  f"'{e.title}' lists {e.duration_months} months but its dates span {real:.0f}"))
                break

    # 3. many expert/advanced skills with zero months of use
    zero = [s.name for s in c.skills if (s.proficiency or "").lower() in ADV and (s.duration_months or 0) == 0
            and s.duration_months is not None]
    if len(zero) >= 3:
        flags.append(Flag("zero_month_expert", 2 if len(zero) >= 5 else 1,
                          f"{len(zero)} expert/advanced skills with 0 months of use"))

    # 4. expert claims contradicted by platform assessments
    low = [s.name for s in c.skills if (s.proficiency or "").lower() in ADV and s.assessment_score is not None
           and s.assessment_score < 35]
    if len(low) >= 3:
        flags.append(Flag("assessment_contradiction", 1,
                          f"{len(low)} expert/advanced skills scored below 35/100 on assessments"))

    # 5. impossible dates
    for e in c.experiences:
        if (e.start and e.end and e.end < e.start) or (e.start and e.start > ref):
            flags.append(Flag("impossible_dates", 2, f"'{e.title}' has an end before its start or starts in the future"))
            break

    # 6. long overlap between two non-current jobs (two full-time jobs at once)
    js = sorted([e for e in c.experiences if e.start and e.end], key=lambda e: e.start)
    for a, b in zip(js, js[1:]):
        if _months(b.start, a.end) > 6:
            flags.append(Flag("overlapping_jobs", 1, f"'{a.title}' and '{b.title}' overlap by more than 6 months"))
            break
    return flags


def multiplier(flags: list[Flag]) -> float:
    s = sum(f.severity for f in flags)
    return 1.0 if s == 0 else 0.6 if s == 1 else 0.3 if s == 2 else 0.1
