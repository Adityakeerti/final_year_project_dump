"""Candidate card shown to annotators (LLM and human). Same card for everyone.

By design the card excludes platform-engagement signals (login recency, response rates,
interview completion, ...): relevance labels judge fit only (docs/final_plan.md §3.4).
It includes JD-constraint fields (location, relocation, notice period, work mode).
"""

from __future__ import annotations

from hiresense.schema import Candidate


def _fmt_date(d):
    return d.isoformat()[:7] if d else "?"


def card(c: Candidate) -> str:
    s = c.signals
    lines = [
        f"CANDIDATE {c.candidate_id}",
        f"Current title: {c.current_title or '-'} | Headline: {c.headline or '-'}",
        f"Location: {c.location or '-'}, {c.country or '-'} | Claimed years of experience: {c.years_experience}",
        f"Notice period (days): {s.notice_period_days} | Preferred work mode: {s.preferred_work_mode} "
        f"| Willing to relocate: {s.willing_to_relocate}",
        f"Summary: {c.summary or '-'}",
        "Career history (most recent first):",
    ]
    for e in c.experiences:
        end = "present" if e.is_current else _fmt_date(e.end)
        lines.append(f"- {e.title} @ {e.company} [{e.industry or '-'}, size {e.company_size or '-'}] "
                     f"{_fmt_date(e.start)} to {end} ({e.duration_months} months): {e.description}")
    if c.education:
        lines.append("Education: " + "; ".join(
            f"{e.degree} {e.field_of_study} @ {e.institution} ({e.start_year}-{e.end_year})" for e in c.education))
    sk = []
    for k in c.skills:
        bits = [k.proficiency or "?", f"{k.duration_months} mo", f"{k.endorsements} endorsements"]
        if k.assessment_score is not None:
            bits.append(f"assessment {k.assessment_score:.0f}/100")
        sk.append(f"{k.name} ({', '.join(bits)})")
    lines.append("Skills: " + ("; ".join(sk) if sk else "-"))
    return "\n".join(lines)
