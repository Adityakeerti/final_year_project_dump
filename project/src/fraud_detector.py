"""
src/fraud_detector.py - Anti-gaming and Honeypot Detection for resumes.
Detects inflated experience claims, zero-duration expert claims, and assessment contradictions.
"""

from __future__ import annotations
from typing import Dict, Any, List, Tuple


def inspect_candidate_authenticity(candidate: Dict[str, Any]) -> Tuple[float, List[str]]:
    """
    Evaluates profile authenticity and returns:
      - penalty_multiplier (float: 0.05 to 1.0)
      - warnings (List of human-readable warning strings)
    """
    profile = candidate.get("profile", {})
    career = candidate.get("career_history", [])
    skills = candidate.get("skills", [])

    warnings = []
    claimed_yoe = float(profile.get("years_of_experience", 0))

    # 1. Check YoE Inflation (Claimed YoE vs actual sum of job durations)
    total_career_months = sum(job.get("duration_months", 0) for job in career)
    actual_career_years = total_career_months / 12.0

    if claimed_yoe > 3 and (claimed_yoe - actual_career_years) >= 4.0:
        warnings.append(
            f"YoE Mismatch: Claims {claimed_yoe:.1f} years, but career history only accounts for {actual_career_years:.1f} years."
        )

    # 2. Check "Instant Expert" Claims (Expert skills with 0 duration)
    zero_dur_expert_count = 0
    contradiction_count = 0

    for s in skills:
        prof = str(s.get("proficiency", "")).lower()
        dur = s.get("duration_months", 0)
        score = s.get("assessment_score", None)

        if prof in ("expert", "advanced") and dur == 0:
            zero_dur_expert_count += 1

        # Assessment Contradiction: Claims expert but scored < 35 on platform test
        if prof in ("expert", "advanced") and score is not None and score < 35:
            contradiction_count += 1

    if zero_dur_expert_count >= 3:
        warnings.append(
            f"Suspicious Skill Claims: {zero_dur_expert_count} 'Expert/Advanced' skills listed with 0 months logged duration."
        )

    if contradiction_count >= 2:
        warnings.append(
            f"Assessment Contradiction: {contradiction_count} skills claimed as Expert scored < 35% on assessments."
        )

    # 3. Check Frequent Job Hopping (instability penalty)
    if len(career) >= 4:
        avg_tenure = total_career_months / len(career)
        if avg_tenure < 10:
            warnings.append(
                f"Job Hopping Pattern: Average tenure is only {avg_tenure:.0f} months across {len(career)} jobs."
            )

    # Determine penalty multiplier based on severity
    flag_count = len(warnings)
    if flag_count == 0:
        penalty = 1.0
    elif flag_count == 1:
        penalty = 0.65   # Moderate caution
    elif flag_count == 2:
        penalty = 0.25   # High suspicion
    else:
        penalty = 0.05   # Definite honeypot / fraudulent profile

    return penalty, warnings
