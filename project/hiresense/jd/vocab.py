"""Skill vocabulary: data-derived (synthetic candidate skill names + frequent dataset2 skills) + a small alias table.

Build once:  python -m hiresense.jd.vocab   -> hiresense/data_files/skills_vocab.json
"""

from __future__ import annotations

import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

VOCAB_FILE = Path(__file__).resolve().parent.parent / "data_files" / "skills_vocab.json"

# canonical -> aliases (only genuinely ambiguous / common variants; extend as needed)
ALIASES = {
    "postgresql": ["postgres", "postgre sql"],
    "kubernetes": ["k8s"],
    "javascript": ["js"],
    "typescript": ["ts"],
    "machine learning": ["ml"],
    "natural language processing": ["nlp"],
    "sentence-transformers": ["sentence transformers", "sbert"],
    "hugging face transformers": ["huggingface", "hugging face"],
    "scikit-learn": ["sklearn", "scikit learn"],
    "amazon web services": ["aws"],
    "google cloud platform": ["gcp", "google cloud"],
    "ci/cd": ["cicd", "continuous integration"],
    "rest apis": ["rest api", "restful api", "restful apis", "rest"],
    "vector database": ["vector databases", "vector db", "vector dbs"],
    "a/b testing": ["a/b test", "a/b tests", "ab testing"],
    "time-series forecasting": ["time series forecasting", "time-series", "time series"],
    "xgboost": ["xgboost-based"],
}
# short/ambiguous tokens that must not be matched as skills on their own
BLOCK = {"go", "r", "c", "rest", "js", "ts", "ml", "ai", "it", "sales", "excel", "map", "agile", "scrum",
         "workflows", "tuning", "api"}
# common English words that are nevertheless real tech skills (kept despite high word frequency)
TECH_WHITELIST = {"linux", "unix", "oracle", "jenkins", "sql", "git", "windows server", "java", "python",
                  "spark", "docker", "redis", "kafka", "flask", "django", "react", "angular", "swift",
                  "ruby", "rails", "perl", "php", "scala", "matlab", "tableau", "excel"}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def build(min_people: int = 30) -> list[str]:
    from hiresense.data import kaggle_pool, synthetic_pool
    names = {_norm(s.name) for c in synthetic_pool() for s in c.skills if s.name}
    cnt = Counter()
    cands, _ = kaggle_pool()
    for c in cands:
        for s in {_norm(k.name) for k in c.skills}:
            cnt[s] += 1
    from wordfreq import zipf_frequency
    for s, n in cnt.items():
        if not (n >= min_people and 2 <= len(s) <= 40 and len(s.split()) <= 4 and re.search(r"[a-z]", s)):
            continue
        # dataset2 skill lists contain generic words ("engineering", "quality"); a single plain word is
        # kept only if it is rare in general English (zipf < 3.0) or a known tech term
        if len(s.split()) == 1 and re.fullmatch(r"[a-z]+", s) and zipf_frequency(s, "en") >= 3.0 \
                and s not in TECH_WHITELIST:
            continue
        names.add(s)
    for canon, al in ALIASES.items():
        names.add(canon)
    vocab = sorted(names)
    VOCAB_FILE.parent.mkdir(parents=True, exist_ok=True)
    VOCAB_FILE.write_text(json.dumps({"skills": vocab, "aliases": ALIASES}, indent=0))
    return vocab


@lru_cache(maxsize=1)
def _matcher():
    data = json.loads(VOCAB_FILE.read_text())
    surface = {}
    for s in data["skills"]:
        if s not in BLOCK:
            surface[s] = s
    for canon, al in data["aliases"].items():
        for a in al:
            if a not in BLOCK:
                surface[a] = canon
    # longest first so "apache spark" wins over "spark"
    keys = sorted(surface, key=len, reverse=True)
    pat = re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(k) for k in keys) + r")(?![a-z0-9])")
    return pat, surface


def extract_skills(text: str) -> list[str]:
    pat, surface = _matcher()
    out, seen = [], set()
    for m in pat.finditer(text.lower()):
        canon = surface[m.group(1)]
        if canon not in seen:
            seen.add(canon)
            out.append(canon)
    return out


def canonical(skill: str) -> str:
    _, surface = _matcher()
    return surface.get(_norm(skill), _norm(skill))


if __name__ == "__main__":
    v = build()
    print(f"{len(v)} skills -> {VOCAB_FILE}")
