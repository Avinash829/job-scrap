"""Tests for Eligibility Evaluator, Rule-Based Relevance Scorer, and Adapter Registry."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from app.govt.adapters.registry import ADAPTER_CLASSES, build_adapter
from app.govt.core.registry import GovtSourceRegistry
from app.govt.domain.entities import GovtVacancy, UserEligibilityProfile
from app.govt.domain.enums import (
    ApplicationStatus,
    EligibilityStatus,
    GovtCategory,
    GovtSector,
    QualificationLevel,
    RelevanceTier,
)
from app.govt.eligibility.evaluator import compute_application_status, evaluate_eligibility
from app.govt.eligibility.scorer import score_vacancy


def _base_profile() -> UserEligibilityProfile:
    return UserEligibilityProfile(
        country="India",
        domicile_state="Andhra Pradesh",
        highest_completed_qualification=QualificationLevel.TWELFTH,
        completed_qualifications=[QualificationLevel.TENTH, QualificationLevel.TWELFTH],
        graduation_year=2027,
        engineering_branch="Computer Science and Engineering",
    )


def _vacancy(**kw) -> GovtVacancy:
    defaults = dict(
        vacancy_key="test:1",
        source_id="test",
        external_id="1",
        title="Software Developer",
        organization="ISRO",
        govt_category=GovtCategory.CENTRAL_GOVT,
        sector=GovtSector.IT_CS,
        is_technical=True,
        location="All India",
    )
    defaults.update(kw)
    return GovtVacancy(**defaults)


def test_12th_pass_vacancy_is_eligible_now():
    profile = _base_profile()
    v = _vacancy(
        title="SSC CHSL Lower Division Clerk (10+2)",
        min_qualification=QualificationLevel.TWELFTH,
        sector=GovtSector.CLERICAL,
        is_technical=False,
    )
    res = evaluate_eligibility(v, profile)
    assert res.status == EligibilityStatus.ELIGIBLE_NOW


def test_final_year_2027_not_automatically_eligible_for_degree():
    profile = _base_profile()

    # Case 1: Explicitly bans final-year students -> NOT_ELIGIBLE
    v_banned = _vacancy(
        title="Scientist/Engineer CS",
        min_qualification=QualificationLevel.BTECH,
        required_specialization="Computer Science",
        final_year_eligible=False,
    )
    assert evaluate_eligibility(v_banned, profile).status == EligibilityStatus.NOT_ELIGIBLE

    # Case 2: Cutoff before June 2027 -> NOT_ELIGIBLE
    v_early_cutoff = _vacancy(
        title="Scientist/Engineer CS",
        min_qualification=QualificationLevel.BTECH,
        required_specialization="Computer Science",
        qualification_cutoff_date=datetime(2026, 12, 31, tzinfo=timezone.utc),
    )
    assert evaluate_eligibility(v_early_cutoff, profile).status == EligibilityStatus.NOT_ELIGIBLE

    # Case 3: Cutoff after June 2027 -> POTENTIALLY_ELIGIBLE
    v_future_cutoff = _vacancy(
        title="ISRO Scientist/Engineer CS",
        min_qualification=QualificationLevel.BTECH,
        required_specialization="Computer Science",
        qualification_cutoff_date=datetime(2027, 8, 31, tzinfo=timezone.utc),
    )
    assert evaluate_eligibility(v_future_cutoff, profile).status == EligibilityStatus.POTENTIALLY_ELIGIBLE

    # Case 4: Cutoff unknown, final-year unstated -> NOT eligible_now (requires verification / potentially)
    v_unknown = _vacancy(
        title="NIC Scientist B",
        min_qualification=QualificationLevel.BTECH,
        required_specialization="Computer Science",
    )
    res = evaluate_eligibility(v_unknown, profile)
    assert res.status != EligibilityStatus.ELIGIBLE_NOW
    assert len(res.missing_info) > 0


def test_non_cs_branch_is_not_eligible_even_if_high_relevance():
    profile = _base_profile()
    v = _vacancy(
        title="Junior Engineer (Civil Engineering)",
        min_qualification=QualificationLevel.BTECH,
        required_specialization="Civil Engineering",
        final_year_eligible=True,
    )
    res = evaluate_eligibility(v, profile)
    assert res.status == EligibilityStatus.NOT_ELIGIBLE


def test_age_limit_verification_and_checks():
    profile = _base_profile()
    v = _vacancy(
        title="SSC CHSL 10+2",
        min_qualification=QualificationLevel.TWELFTH,
        min_age=18,
        max_age=27,
    )
    # Without DOB -> must require verification
    assert evaluate_eligibility(v, profile).status == EligibilityStatus.REQUIRES_VERIFICATION

    # With DOB making candidate 21 yrs old -> ELIGIBLE_NOW
    profile.dob = date(2005, 5, 1)
    assert evaluate_eligibility(v, profile).status == EligibilityStatus.ELIGIBLE_NOW


def test_relevance_scoring_separates_from_eligibility():
    profile = _base_profile()
    v = _vacancy(
        title="Scientist/Engineer – Computer Science",
        organization="ISRO",
        govt_category=GovtCategory.CENTRAL_GOVT,
        sector=GovtSector.IT_CS,
        is_technical=True,
        location="Andhra Pradesh",
    )
    rel = score_vacancy(v, profile)
    assert rel.score >= 65.0
    assert rel.tier == RelevanceTier.HIGH
    assert any("Computer Science" in r for r in rel.reasons)


def test_application_status_lifecycle():
    now = datetime(2026, 12, 3, tzinfo=timezone.utc)
    assert compute_application_status(now + timedelta(days=5), None, now) == ApplicationStatus.UPCOMING
    assert compute_application_status(None, now - timedelta(days=1), now) == ApplicationStatus.CLOSED
    assert compute_application_status(None, now + timedelta(days=3), now) == ApplicationStatus.CLOSING_SOON
    assert compute_application_status(None, now + timedelta(days=20), now) == ApplicationStatus.OPEN


def test_all_registry_sources_have_dedicated_adapters():
    reg = GovtSourceRegistry()
    for cfg in reg.all_sources():
        assert cfg.id in ADAPTER_CLASSES
        adapter = build_adapter(cfg)
        assert adapter.source_id == cfg.id
