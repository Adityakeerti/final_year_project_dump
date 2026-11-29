"""Candidate -> evidence chunks (narrative-first).

Chunks are the units the dense model embeds and that requirements are matched against.
  kind="summary"  the profile summary
  kind="job"      one per experience: "<title> at <company>: <description>"
  kind="skills"   the skills list (weak evidence; kept separate so it can be down-weighted)
`include_titles=False` drops titles/headline (used by the dataset2 benchmark to avoid label leakage).
"""

from __future__ import annotations

from dataclasses import dataclass

from hiresense.schema import Candidate


@dataclass(frozen=True)
class Chunk:
    kind: str
    text: str
    job_index: int = -1      # index into candidate.experiences for kind="job"


def chunks(c: Candidate, include_titles: bool = True, max_chars: int = 1200) -> list[Chunk]:
    out: list[Chunk] = []
    if c.summary:
        out.append(Chunk("summary", c.summary[:max_chars]))
    for i, e in enumerate(c.experiences):
        body = e.description or ""
        if not include_titles and not body:
            continue          # a bare company name carries no evidence
        head = f"{e.title} at {e.company}" if include_titles else (e.company or "")
        text = f"{head}: {body}" if body else head
        if text.strip(": "):
            out.append(Chunk("job", text[:max_chars], i))
    names = c.skill_names()
    if names:
        out.append(Chunk("skills", ("Skills: " + ", ".join(names))[:max_chars]))
    return out


def full_text(c: Candidate, include_titles: bool = True) -> str:
    parts = []
    if include_titles:
        parts += [c.current_title, c.headline]
    parts += [ch.text for ch in chunks(c, include_titles)]
    return " ".join(p for p in parts if p)
