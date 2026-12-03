"""Transparent rule-based Eligibility Evaluator for Government Vacancies.

Strictly separates Eligibility from Relevance and never makes unsupported
eligibility claims for final-year B.Tech students.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timezone

from app.govt.domain.entities import (
    EligibilityAssessment,
    GovtVacancy,
    UserEligibilityProfile,
)
from app.govt.domain.enums import (
    ApplicationStatus,
    EligibilityStatus,
    GovtCategory,
    QualificationLevel,
)

_CS_ALLOW = re.compile(
    r"\b(computer\s+science|cse|cs\b|information\s+technology|\bit\b|software|"
    r"artificial\s+intelligence|data\s+science|all\s+branches|any\s+(?:engineering|discipline|graduate)|"
    r"circuit\s+branches)\b",
    re.I,
)
_OTHER_ONLY_BRANCH = re.compile(
    r"\b(mbbs|bds|bams|bhms|nursing|staff\s+nurse|pharmac(?:y|ist)|veterinary|"
    r"ll\.?b|law\s+graduate|chartered\s+accountant|\bca\b|civil\s+engineering|"
    r"mechanical\s+engineering|chemical\s+engineering|metallurgy|mining|"
    r"agriculture|horticulture|b\.?ed\b|d\.?el\.?ed)\b",
    re.I,
)

_GRADUATE_LEVELS = {
    QualificationLevel.ANY_GRADUATE,
    QualificationLevel.BTECH,
    QualificationLevel.BE,
    QualificationLevel.BSC,
    QualificationLevel.BCA,
}
_PG_LEVELS = {QualificationLevel.MTECH, QualificationLevel.MCA}
_COMPLETED_RANK = {
    QualificationLevel.TENTH: 1,
    QualificationLevel.TWELFTH: 2,
    QualificationLevel.DIPLOMA: 3,
    QualificationLevel.BCA: 4,
    QualificationLevel.BSC: 4,
    QualificationLevel.ANY_GRADUATE: 4,
    QualificationLevel.BE: 5,
    QualificationLevel.BTECH: 5,
    QualificationLevel.MCA: 6,
    QualificationLevel.MTECH: 6,
    QualificationLevel.OTHER: 0,
}


def compute_application_status(
    opening_date: datetime | None,
    closing_date: datetime | None,
    now: datetime | None = None,
) -> ApplicationStatus:
    now = now or datetime.now(timezone.utc)
    if opening_date and opening_date > now:
        return ApplicationStatus.UPCOMING
    if closing_date:
        if closing_date < now:
            return ApplicationStatus.CLOSED
        if (closing_date - now).days <= 7:
            return ApplicationStatus.CLOSING_SOON
    return ApplicationStatus.OPEN


def _age_on(dob: date, ref_dt: datetime) -> float:
    ref_d = ref_dt.date()
    years = ref_d.year - dob.year
    if (ref_d.month, ref_d.day) < (dob.month, dob.day):
        years -= 1
    return float(years)


def evaluate_eligibility(
    vacancy: GovtVacancy,
    profile: UserEligibilityProfile,
    now: datetime | None = None,
) -> EligibilityAssessment:
    """Assess eligibility against profile without guessing unsupported details."""
    now = now or datetime.now(timezone.utc)
    reasons: list[str] = []
    missing: list[str] = []
    hard_ineligible = False
    needs_verification = False
    potentially_eligible = False

    blob = " ".join(
        filter(
            None,
            [
                vacancy.title,
                vacancy.required_degree,
                vacancy.required_specialization,
                " ".join(vacancy.educational_qualifications),
                vacancy.description,
            ],
        )
    )

    # 1. Experience check
    if vacancy.experience_min_years is not None and vacancy.experience_min_years > profile.experience_years:
        hard_ineligible = True
        reasons.append(
            f"Requires {vacancy.experience_min_years:g}+ years of experience (profile has {profile.experience_years:g} yrs)."
        )

    # 2. Strictly unrelated specialization / profession gate
    if _OTHER_ONLY_BRANCH.search(blob) and not _CS_ALLOW.search(blob):
        hard_ineligible = True
        reasons.append("Notification targets a non-CS/non-general specialization.")
    elif vacancy.required_specialization and not _CS_ALLOW.search(vacancy.required_specialization):
        hard_ineligible = True
        reasons.append(f"Requires specialization ({vacancy.required_specialization}) outside CS/IT.")

    # 3. Education & Final-Year Cutoff Check
    min_q = vacancy.min_qualification
    user_completed_rank = max(
        [_COMPLETED_RANK.get(q, 0) for q in profile.completed_qualifications]
        + [_COMPLETED_RANK.get(profile.highest_completed_qualification, 2)]
    )

    if min_q is None:
        needs_verification = True
        missing.append("Required educational qualification not specified; verify notification PDF.")
    elif min_q in (QualificationLevel.TENTH, QualificationLevel.TWELFTH):
        if user_completed_rank >= _COMPLETED_RANK[min_q]:
            reasons.append(f"Completed qualification ({profile.highest_completed_qualification.value}) meets {min_q.value} requirement.")
        else:
            hard_ineligible = True
            reasons.append(f"Requires {min_q.value} qualification.")
    elif min_q == QualificationLevel.DIPLOMA:
        if QualificationLevel.DIPLOMA in profile.completed_qualifications or user_completed_rank >= 5:
            reasons.append("Diploma / Engineering qualification matches.")
        else:
            needs_verification = True
            missing.append("Verify whether pursuing B.Tech is accepted in lieu of Diploma.")
    elif min_q in _PG_LEVELS:
        if user_completed_rank >= 6:
            reasons.append(f"Completed qualification satisfies {min_q.value}.")
        elif any(q in (vacancy.educational_qualifications or []) for q in ("B.Tech", "B.E.", "Graduate")):
            needs_verification = True
            missing.append("Notification mentions both UG and PG degrees; verify post-wise qualification.")
        else:
            hard_ineligible = True
            reasons.append(f"Requires postgraduate qualification ({min_q.value}).")
    elif min_q in _GRADUATE_LEVELS:
        if user_completed_rank >= _COMPLETED_RANK[min_q]:
            reasons.append("Completed degree meets graduation requirement.")
        else:
            # User is currently a final-year B.Tech CSE student graduating in profile.graduation_year
            expected_grad = datetime(profile.graduation_year, 6, 30, tzinfo=timezone.utc)
            if vacancy.final_year_eligible is False:
                hard_ineligible = True
                reasons.append("Notification explicitly excludes final-year / appearing students.")
            elif vacancy.final_year_eligible is True:
                if vacancy.qualification_cutoff_date and vacancy.qualification_cutoff_date < expected_grad:
                    hard_ineligible = True
                    reasons.append(
                        f"Final-year allowance requires degree completion by {vacancy.qualification_cutoff_date.strftime('%d %b %Y')} (before {profile.graduation_year} graduation)."
                    )
                elif vacancy.qualification_cutoff_date is not None:
                    potentially_eligible = True
                    reasons.append(
                        f"Final-year students allowed; cutoff ({vacancy.qualification_cutoff_date.strftime('%d %b %Y')}) fits {profile.graduation_year} graduation."
                    )
                else:
                    potentially_eligible = True
                    reasons.append("Final-year / appearing students explicitly allowed by notification.")
                    missing.append(f"Verify qualification cutoff date matches {profile.graduation_year} graduation.")
            elif vacancy.qualification_cutoff_date is not None:
                if vacancy.qualification_cutoff_date >= expected_grad:
                    potentially_eligible = True
                    reasons.append(
                        f"Qualification cutoff ({vacancy.qualification_cutoff_date.strftime('%d %b %Y')}) falls on/after expected {profile.graduation_year} graduation."
                    )
                else:
                    hard_ineligible = True
                    reasons.append(
                        f"Degree must be completed by {vacancy.qualification_cutoff_date.strftime('%d %b %Y')} (before {profile.graduation_year} graduation)."
                    )
            else:
                potentially_eligible = True
                needs_verification = True
                reasons.append(
                    f"Degree required; user is final-year B.Tech CSE ({profile.graduation_year} batch)."
                )
                missing.append("Graduation completion cutoff date must be checked in official PDF.")

    # 4. Age Check (only if limits stated)
    if vacancy.min_age is not None or vacancy.max_age is not None:
        if profile.dob is None:
            missing.append("Age eligibility must be verified against official age limits.")
            if not hard_ineligible:
                needs_verification = True
        else:
            ref_dt = vacancy.age_cutoff_date or vacancy.closing_date or now
            age = _age_on(profile.dob, ref_dt)
            if vacancy.min_age is not None and age < vacancy.min_age:
                hard_ineligible = True
                reasons.append(f"Age ({int(age)}) is below minimum age ({vacancy.min_age}).")
            elif vacancy.max_age is not None and age > vacancy.max_age:
                if profile.category and profile.category.upper() in ("OBC", "SC", "ST", "PWBD") and vacancy.age_relaxation:
                    needs_verification = True
                    missing.append(f"Exceeds unreserved max age ({vacancy.max_age}); verify {profile.category} age relaxation.")
                else:
                    hard_ineligible = True
                    reasons.append(f"Age ({int(age)}) exceeds maximum age ({vacancy.max_age}).")
            else:
                reasons.append(f"Age ({int(age)}) falls within stated limits.")

    # 5. State domicile check for other states
    if vacancy.govt_category == GovtCategory.OTHER_STATE:
        needs_verification = True
        missing.append(f"Other-state recruitment: verify {profile.domicile_state} domicile & local language eligibility.")
    elif vacancy.govt_category == GovtCategory.AP_GOVT and "andhra" in profile.domicile_state.lower():
        reasons.append("Matches Andhra Pradesh domicile.")

    # Determine final distinct status
    if hard_ineligible:
        status = EligibilityStatus.NOT_ELIGIBLE
    elif potentially_eligible and not needs_verification:
        status = EligibilityStatus.POTENTIALLY_ELIGIBLE
    elif needs_verification:
        status = EligibilityStatus.POTENTIALLY_ELIGIBLE if potentially_eligible and missing else EligibilityStatus.REQUIRES_VERIFICATION
    else:
        status = EligibilityStatus.ELIGIBLE_NOW

    return EligibilityAssessment(
        status=status,
        reasons=reasons,
        missing_info=missing,
    )
