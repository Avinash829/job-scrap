"""Transparent rule-based Relevance Scorer for Government Vacancies.

Scores alignment with the user's interests, technical background, preferred
locations, and government focus WITHOUT conflating relevance with eligibility.
"""
from __future__ import annotations

import re

from app.govt.domain.entities import (
    GovtVacancy,
    RelevanceAssessment,
    UserEligibilityProfile,
)
from app.govt.domain.enums import GovtCategory, GovtSector, RelevanceTier

_TECH_CS_TERMS = re.compile(
    r"\b(computer\s+science|cse|software|it\s+officer|scientist|ai|ml|"
    r"machine\s+learning|data\s+science|cyber\s*security|developer|programmer|"
    r"system\s+analyst|information\s+technology|nic|isro|drdo|barc|nielit)\b",
    re.I,
)


def score_vacancy(
    vacancy: GovtVacancy,
    profile: UserEligibilityProfile,
) -> RelevanceAssessment:
    score = 0.0
    reasons: list[str] = []
    blob = " ".join(
        filter(
            None,
            [
                vacancy.title,
                vacancy.organization,
                vacancy.department,
                vacancy.required_specialization,
                " ".join(vacancy.educational_qualifications),
                vacancy.description,
            ],
        )
    )
    lower_blob = blob.lower()

    # Check excluded categories first
    for excl in profile.excluded_categories:
        if excl and excl.lower() in lower_blob or excl.lower() == vacancy.sector.value:
            return RelevanceAssessment(
                score=0.0,
                tier=RelevanceTier.LOW,
                reasons=[f"Matches excluded category: {excl}"],
            )

    # 1. Domain & Technical CS Alignment (up to 40 pts)
    if _TECH_CS_TERMS.search(blob):
        score += 35.0
        reasons.append("Matches Computer Science / Technical government profile.")
    elif vacancy.is_technical:
        score += 22.0
        reasons.append("Technical government recruitment.")

    if vacancy.sector in profile.preferred_sectors:
        score += 12.0
        reasons.append(f"Preferred sector: {vacancy.sector.value.replace('_', ' ').title()}.")

    # 2. Declared Interests Match (up to 25 pts)
    interest_hits = [i for i in profile.interests if i.lower() in lower_blob]
    if interest_hits:
        score += min(25.0, len(interest_hits) * 10.0)
        reasons.append(f"Matches interest(s): {', '.join(interest_hits[:3])}.")

    # 3. Government Jurisdiction Focus (up to 20 pts)
    if vacancy.govt_category == GovtCategory.AP_GOVT:
        score += 20.0
        reasons.append("Primary focus: Andhra Pradesh State Government.")
    elif vacancy.govt_category in (GovtCategory.CENTRAL_GOVT, GovtCategory.PSU, GovtCategory.AUTONOMOUS):
        score += 16.0
        reasons.append("Primary focus: Central Government / PSU / Autonomous.")
    elif vacancy.govt_category == GovtCategory.OTHER_STATE:
        score += 6.0
        reasons.append("Secondary focus: Other State Government.")

    # 4. Location Preference (up to 10 pts)
    loc = (vacancy.location or "").lower()
    if any(pl.lower() in loc for pl in profile.preferred_locations) or "all india" in loc:
        score += 10.0
        reasons.append(f"Preferred location ({vacancy.location or 'All India'}).")

    # 5. Non-technical 12th / General Graduate baseline interest boost
    if vacancy.sector in (GovtSector.BANKING, GovtSector.ADMINISTRATION, GovtSector.RAILWAYS, GovtSector.CLERICAL):
        if any(k in [i.lower() for i in profile.interests] for k in ("banking", "general graduate recruitment", "12th pass recruitment", "administrative jobs")):
            score += 8.0
            reasons.append("Matches general / administrative / banking interest.")

    final_score = round(min(100.0, score), 1)
    if final_score >= 65.0:
        tier = RelevanceTier.HIGH
    elif final_score >= 38.0:
        tier = RelevanceTier.MEDIUM
    else:
        tier = RelevanceTier.LOW

    if not reasons:
        reasons.append("General government vacancy notice.")

    return RelevanceAssessment(score=final_score, tier=tier, reasons=reasons)
