"""JD text -> JobSpec. Rule-based and deterministic; no JD-specific constants.

1. Header fields (title, location, experience, notice) via regex.
2. Section detection: a heading is a short line without terminal punctuation. Each section is
   classified by keywords into must / nice / duty / not / ideal / other (company blurb, culture...).
3. Requirement units = sentences/bullets inside must / nice / duty / not / ideal sections.
   If no requirement section is found, fall back to sentences with requirement cues.
4. Skills are extracted from requirement units with the data-derived vocabulary.
"""

from __future__ import annotations

import re

from hiresense.jd.vocab import extract_skills
from hiresense.schema import JobSpec, Requirement

SECTION_RULES = [
    ("not", r"not a fit|do not want|don't want|not looking|disqualif|explicitly not|not for you|avoid"),
    ("nice", r"nice to have|nice-to-have|would like|bonus|preferred|plus|won't reject|good to have|desirable"),
    ("must", r"must have|must-have|absolutely need|requirements?|required|qualifications?|what you need|"
             r"what we need|you have|skills inventory|who you are|essential"),
    ("duty", r"what you will do|what you'll do|what you'd|responsibilit|the role|your day|in this role|"
             r"day to day|you will"),
    ("ideal", r"ideal candidate|read between the lines|we are looking for|we're looking for|about you"),
    ("other", r"about (us|the company)|company|culture|vibe|benefit|perks|logistics|comp|salary|"
              r"how to apply|honest|equal opportunity|location"),
]
# sentences that are commentary rather than requirements (dropped unless they name a skill)
FILLER = re.compile(r"^(we|we're|we've|we'd|our|this|that|again|yes|most jds|if you've never|it's|"
                    r"these|those|here|so)\b", re.I)
LOGISTICS = re.compile(r"notice period|relocat|located in|based in|visa|active on|work from|in-office|"
                       r"office days|salary|compensation", re.I)
REQ_CUES = re.compile(r"\b(experience|years?|proficien|knowledge|familiar|strong|hands-on|ability|"
                      r"built|shipped|production|must|expert)\b", re.I)
CITIES = ["bengaluru", "bangalore", "mumbai", "navi mumbai", "pune", "hyderabad", "chennai", "delhi",
          "new delhi", "delhi ncr", "ncr", "noida", "gurugram", "gurgaon", "kolkata", "ahmedabad", "jaipur",
          "kochi", "trivandrum", "chandigarh", "indore", "coimbatore", "lucknow", "dehradun"]
COUNTRIES = ["india", "usa", "united states", "uk", "united kingdom", "canada", "germany", "singapore",
             "uae", "australia"]


def _is_heading(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 80 or len(s.split()) > 12:
        return False
    if re.search(r"[.:;,]$", s) and not s.endswith(":"):
        return False
    return not re.match(r"^(job description|company|location|employment|experience required)\s*:", s, re.I)


def _classify(heading: str) -> str | None:
    h = heading.lower()
    for kind, pat in SECTION_RULES:
        if re.search(pat, h):
            return kind
    return None


def _sentences(block: str) -> list[str]:
    out = []
    for line in block.splitlines():
        line = line.strip(" -•*\t")
        if not line:
            continue
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line):
            s = s.strip()
            if len(s.split()) >= 2:
                out.append(s)
    return out


def _years(text: str) -> tuple[float | None, float | None]:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:–|-|to)\s*(\d+(?:\.\d+)?)\s*\+?\s*(?:years|yrs)", text, re.I)
    if m:
        return float(m[1]), float(m[2])
    m = re.search(r"(\d+(?:\.\d+)?)\s*\+\s*(?:years|yrs)", text, re.I)
    if m:
        return float(m[1]), None
    return None, None


def parse(text: str) -> JobSpec:
    lines = text.splitlines()
    first = next((l for l in lines if l.strip()), "")
    title = re.sub(r"^job description\s*:\s*", "", first.strip(), flags=re.I)
    header = "\n".join(lines[:12])

    # ---- header fields ----
    exp_line = next((l for l in lines if re.match(r"\s*experience( required)?\s*:", l, re.I)), "")
    yoe_min, yoe_max = _years(exp_line) if exp_line else (None, None)
    loc_line = next((l for l in lines if re.match(r"\s*location\s*:", l, re.I)), "")
    loc_low = loc_line.lower()
    locations = [c for c in CITIES if re.search(rf"(?<![a-z]){re.escape(c)}(?![a-z])", loc_low)]
    locations += [c for c in COUNTRIES if re.search(rf"(?<![a-z]){re.escape(c)}(?![a-z])", loc_low)]
    work_modes = [m for m in ("remote", "hybrid", "onsite") if m in loc_low.replace("on-site", "onsite")]
    relocation_ok = True if "relocat" in loc_low else None
    notice = None
    for l in lines:
        if "notice" in l.lower():
            m = re.search(r"(\d{2,3})\s*(?:-\s*)?days?", l, re.I)
            if m:
                notice = int(m[1])
                break

    # ---- sections ----
    sections: list[tuple[str, list[str]]] = [("other", [])]
    for l in lines[1:]:
        if re.match(r"\s*(company|location|employment type|experience required)\s*:", l, re.I):
            continue
        kind = _classify(l) if _is_heading(l) else None
        if kind is not None:     # short line naming a known section -> new section
            sections.append((kind, []))
        else:
            sections[-1][1].append(l)

    reqs: list[Requirement] = []
    for kind, body in sections:
        if kind == "other":
            continue
        rk = {"must": "must", "ideal": "must", "duty": "duty", "nice": "nice", "not": "not"}[kind]
        for s in _sentences("\n".join(body)):
            sk = extract_skills(s)
            # logistics sentences are handled as structured constraints, not as work requirements
            if LOGISTICS.search(s) or (FILLER.match(s) and not sk):
                continue
            reqs.append(Requirement(text=s, kind=rk, skills=sk))
    if not any(r.kind in ("must", "duty") for r in reqs):
        body = "\n".join(lines[1:])
        for s in _sentences(body):
            if REQ_CUES.search(s):
                reqs.append(Requirement(text=s, kind="must", skills=extract_skills(s)))

    must_sk, nice_sk = [], []
    for r in reqs:
        target = must_sk if r.kind in ("must", "duty") else nice_sk if r.kind == "nice" else None
        if target is not None:
            for s in r.skills:
                if s not in must_sk and s not in nice_sk:
                    target.append(s)

    if yoe_min is None:   # experience may be stated in a requirement sentence instead of the header
        for r in reqs:
            if r.kind == "must":
                yoe_min, yoe_max = _years(r.text)
                if yoe_min is not None:
                    break

    return JobSpec(title=title, raw_text=text, requirements=reqs, skills_must=must_sk, skills_nice=nice_sk,
                   yoe_min=yoe_min, yoe_max=yoe_max, locations=locations, relocation_ok=relocation_ok,
                   work_modes=work_modes, notice_max_days=notice)
