"""Source-agnostic data model for Hire Sense v2.

Every data source (synthetic JSON, Kaggle structured CSVs, later PDF résumés) is converted
into these dataclasses by an adapter. Fields a source does not provide stay None/empty,
and every scorer must treat missing data as "unknown", never as "bad".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class Experience:
    title: str = ""
    company: str = ""
    description: str = ""
    start: Optional[date] = None
    end: Optional[date] = None          # None + is_current=True means "present"
    is_current: bool = False
    duration_months: Optional[float] = None   # as stated by the source (may disagree with dates)
    industry: str = ""
    company_size: str = ""


@dataclass
class Skill:
    name: str
    proficiency: Optional[str] = None   # beginner / intermediate / advanced / expert
    duration_months: Optional[float] = None
    endorsements: Optional[int] = None
    assessment_score: Optional[float] = None  # 0-100, platform-verified if available


@dataclass
class Education:
    institution: str = ""
    degree: str = ""
    field_of_study: str = ""
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    tier: Optional[str] = None


@dataclass
class Signals:
    """Platform behaviour signals (synthetic pool only). Never used for relevance; shown as availability."""
    last_active: Optional[date] = None
    open_to_work: Optional[bool] = None
    response_rate: Optional[float] = None
    avg_response_hours: Optional[float] = None
    interview_completion_rate: Optional[float] = None
    offer_acceptance_rate: Optional[float] = None
    notice_period_days: Optional[int] = None
    preferred_work_mode: Optional[str] = None
    willing_to_relocate: Optional[bool] = None
    github_activity: Optional[float] = None
    verified_email: Optional[bool] = None
    verified_phone: Optional[bool] = None


@dataclass
class Candidate:
    candidate_id: str
    source: str
    headline: str = ""
    current_title: str = ""
    summary: str = ""
    location: str = ""
    country: str = ""
    years_experience: Optional[float] = None   # self-reported
    experiences: list[Experience] = field(default_factory=list)
    skills: list[Skill] = field(default_factory=list)
    education: list[Education] = field(default_factory=list)
    signals: Signals = field(default_factory=Signals)
    reference_date: Optional[date] = None      # "today" for this dataset snapshot

    def skill_names(self) -> list[str]:
        return [s.name for s in self.skills if s.name]


@dataclass
class Requirement:
    text: str
    kind: str = "must"     # "must" | "nice"
    skills: list[str] = field(default_factory=list)


@dataclass
class JobSpec:
    """Everything the engine knows about a job comes from here (output of jd.parser)."""
    title: str
    raw_text: str
    requirements: list[Requirement] = field(default_factory=list)
    skills_must: list[str] = field(default_factory=list)
    skills_nice: list[str] = field(default_factory=list)
    yoe_min: Optional[float] = None
    yoe_max: Optional[float] = None
    locations: list[str] = field(default_factory=list)
    relocation_ok: Optional[bool] = None
    work_modes: list[str] = field(default_factory=list)
    notice_max_days: Optional[int] = None
