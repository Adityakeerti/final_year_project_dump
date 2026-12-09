"""
src/loader.py - Data ingestion & text representation for Hire Sense.
Handles loading job descriptions (.docx/.txt) and candidate profiles (.json/.jsonl).
"""

from __future__ import annotations
import json
import os
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Any, Optional


def load_job_description(jd_path: str) -> str:
    """
    Extracts text from a Job Description file (.docx, .txt, or markdown).
    Uses standard library zipfile parsing if python-docx is not installed.
    """
    path = Path(jd_path)
    if not path.exists():
        raise FileNotFoundError(f"Job description file not found: {jd_path}")

    suffix = path.suffix.lower()

    if suffix == ".docx":
        # 1. Try python-docx if available
        try:
            import docx
            doc = docx.Document(path)
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            return "\n".join(paragraphs)
        except ImportError:
            # 2. Robust fallback using standard library zipfile + XML
            with zipfile.ZipFile(path) as z:
                tree = ET.fromstring(z.read("word/document.xml"))
                ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                paragraphs = []
                for p_node in tree.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
                    texts = [t.text for t in p_node.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t") if t.text]
                    line = "".join(texts).strip()
                    if line:
                        paragraphs.append(line)
                return "\n".join(paragraphs)

    # For .txt, .md, or other text formats
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read().strip()


def load_candidates(candidates_path: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Loads candidate profiles from either a .json (array) or a .jsonl file.
    """
    path = Path(candidates_path)
    if not path.exists():
        raise FileNotFoundError(f"Candidate file not found: {candidates_path}")

    candidates = []

    if path.suffix.lower() == ".json":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                candidates = data[:limit] if limit else data
            else:
                candidates = [data]
    else:
        # Assume .jsonl format
        with open(path, "r", encoding="utf-8") as f:
            for i, line in enumerate(f):
                if limit and i >= limit:
                    break
                line = line.strip()
                if line:
                    candidates.append(json.loads(line))

    return candidates


def build_candidate_text(candidate: Dict[str, Any], max_chars: int = 1500) -> str:
    """
    Builds a coherent textual narrative of the candidate for semantic embedding.
    Prioritizes actual career work and project descriptions over raw skill lists
    to prevent simple keyword-stuffing gaming.
    """
    profile = candidate.get("profile", {})
    career = candidate.get("career_history", [])
    skills = candidate.get("skills", [])

    parts = []

    # 1. Headline & Professional Summary
    headline = profile.get("headline", "")
    summary = profile.get("summary", "")
    current_title = profile.get("current_title", "")
    yoe = profile.get("years_of_experience", 0)

    parts.append(f"Title: {current_title or headline} with {yoe} years of experience.")
    if summary:
        parts.append(f"Summary: {summary}")

    # 2. Career Experience History (The core narrative)
    if career:
        history_parts = []
        for job in career[:4]:  # Focus on the most recent 4 roles
            title = job.get("title", "")
            company = job.get("company", "")
            desc = job.get("description", "")
            dur = job.get("duration_months", 0)
            history_parts.append(f"- {title} at {company} ({dur} mos): {desc}")
        parts.append("Experience:\n" + "\n".join(history_parts))

    # 3. Top Skills
    if skills:
        top_skills = [s.get("name", "") for s in skills[:15] if s.get("name")]
        if top_skills:
            parts.append("Skills: " + ", ".join(top_skills))

    full_text = "\n\n".join(parts)
    return full_text[:max_chars]
