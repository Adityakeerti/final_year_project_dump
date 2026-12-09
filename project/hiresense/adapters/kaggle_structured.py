"""Adapter: Kaggle "Resume Dataset - Structured" (dataset2: 01_people.csv ... 06_skills.csv).

Data-quality facts (verified 2026-11-26, see docs/final_plan.md §2.3):
  * 54,933 person rows but every résumé appears >= 3 times with different person_ids
    (17,938 profiles after de-duplication). We keep the lowest person_id of each group.
  * Skill rows are duplicated within a person; we de-duplicate case-insensitively.
  * `01_people.name` is actually the résumé headline / target title (no real names).
  * "abilities" are line-wrapped fragments of free text; we re-join them into a summary.
"""

from __future__ import annotations

import csv
import hashlib
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Optional

from hiresense.schema import Candidate, Education, Experience, Skill

csv.field_size_limit(sys.maxsize)

_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], start=1)}
_PRESENT = {"present", "current", "now", "till date", "to date"}


def parse_date(s: str) -> tuple[Optional[date], bool]:
    """Returns (date, is_present). Handles MM/YYYY, MM/YY, YYYY, YYYY/MM, 'June 2015'."""
    s = (s or "").strip().lower()
    if not s or s in {"n/a", "unknown"}:
        return None, False
    if s in _PRESENT:
        return None, True
    m = re.fullmatch(r"(\d{1,2})/(\d{4})", s)
    if m:
        mo, y = int(m[1]), int(m[2])
        return (date(y, mo, 1) if 1 <= mo <= 12 else date(y, 1, 1)), False
    m = re.fullmatch(r"(\d{1,2})/(\d{2})", s)
    if m:
        mo, yy = int(m[1]), int(m[2])
        y = 2000 + yy if yy <= 30 else 1900 + yy
        return (date(y, mo, 1) if 1 <= mo <= 12 else date(y, 1, 1)), False
    m = re.fullmatch(r"(\d{4})/(\d{1,2})?", s)
    if m:
        y = int(m[1])
        mo = int(m[2]) if m[2] else 1
        return date(y, mo if 1 <= mo <= 12 else 1, 1), False
    m = re.fullmatch(r"(\d{4})", s)
    if m:
        return date(int(m[1]), 1, 1), False
    m = re.fullmatch(r"([a-z]+)\s+(\d{4})", s)
    if m and m[1] in _MONTHS:
        return date(int(m[2]), _MONTHS[m[1]], 1), False
    return None, False


def _read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        return list(csv.DictReader(f))


def load(folder: str | Path, limit: Optional[int] = None) -> tuple[list[Candidate], dict]:
    """Load, de-duplicate and convert. Returns (candidates, stats)."""
    folder = Path(folder)
    people = {r["person_id"]: r for r in _read(folder / "01_people.csv")}

    exp = defaultdict(list)
    for r in _read(folder / "04_experience.csv"):
        exp[r["person_id"]].append(r)
    skills = defaultdict(dict)
    for r in _read(folder / "05_person_skills.csv"):
        name = (r.get("skill") or "").strip()
        if name:
            skills[r["person_id"]].setdefault(name.lower(), name)
    abilities = defaultdict(list)
    for r in _read(folder / "02_abilities.csv"):
        a = (r.get("ability") or "").strip()
        if a:
            abilities[r["person_id"]].append(a)
    edu = defaultdict(list)
    for r in _read(folder / "03_education.csv"):
        edu[r["person_id"]].append(r)

    # ---- de-duplicate persons by experience-history signature (aggressive on purpose:
    # same job history with slightly different skill parses is the same résumé, and
    # leaving near-duplicates would leak between benchmark splits) ----
    groups: dict[str, list[str]] = defaultdict(list)
    for pid in people:
        rows = sorted((e["title"], e["firm"], e["start_date"], e["end_date"]) for e in exp[pid])
        sig = repr(rows) if rows else repr(("noexp", sorted(skills[pid])))
        groups[hashlib.md5(sig.encode()).hexdigest()].append(pid)
    keep = sorted((min(g, key=int) for g in groups.values()), key=int)

    # reference date = latest explicit date in the data (used for "Present")
    latest = date(2000, 1, 1)
    for rows in exp.values():
        for e in rows:
            for k in ("start_date", "end_date"):
                d, _ = parse_date(e[k])
                if d and d.year <= 2024 and d > latest:
                    latest = d

    out: list[Candidate] = []
    for pid in keep:
        if limit is not None and len(out) >= limit:
            break
        exps = []
        for e in exp[pid]:
            s, _ = parse_date(e["start_date"])
            en, cur = parse_date(e["end_date"])
            exps.append(Experience(title=e["title"].strip(), company=e["firm"].strip(),
                                   start=s, end=en, is_current=cur))
        out.append(Candidate(
            candidate_id=f"K{int(pid):06d}",
            source="kaggle_structured",
            headline=people[pid]["name"].strip(),
            summary=" ".join(abilities[pid]),
            experiences=exps,
            skills=[Skill(name=n) for n in skills[pid].values()],
            education=[Education(institution=r["institution"], degree=r["program"]) for r in edu[pid]],
            reference_date=latest,
        ))
    stats = {"person_rows": len(people), "unique_persons": len(keep),
             "duplicate_rows_removed": len(people) - len(keep), "reference_date": latest.isoformat()}
    return out, stats
