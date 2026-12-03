"""Tests for Government Jobs Portal storage, registry, and profile."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.govt.core.registry import GovtSourceRegistry
from app.govt.db.repository import GovtRepository, GovtVacancyFilter
from app.govt.domain.entities import GovtVacancy, SourceRunRecord, VacancyTrackingState
from app.govt.domain.enums import (
    ApplicationStatus,
    EligibilityStatus,
    GovtCategory,
    GovtSector,
    QualificationLevel,
    RelevanceTier,
    SourceFetchStatus,
)


def _sample_vacancy(key: str = "appsc:101", title: str = "Assistant Executive Engineer", notif: str | None = "NOTIF-01/2026") -> GovtVacancy:
    now = datetime.now(timezone.utc)
    return GovtVacancy(
        vacancy_key=key,
        source_id="appsc",
        external_id=key.split(":", 1)[1],
        title=title,
        organization="Andhra Pradesh Public Service Commission",
        notification_number=notif,
        govt_category=GovtCategory.AP_GOVT,
        sector=GovtSector.ENGINEERING,
        is_technical=True,
        location="Andhra Pradesh",
        vacancies_count=45,
        educational_qualifications=["B.Tech", "B.E."],
        min_qualification=QualificationLevel.BTECH,
        closing_date=now + timedelta(days=15),
        application_status=ApplicationStatus.OPEN,
        eligibility_status=EligibilityStatus.POTENTIALLY_ELIGIBLE,
        relevance_score=82.5,
        relevance_tier=RelevanceTier.HIGH,
    )


def test_source_registry_loads_all_groups():
    reg = GovtSourceRegistry()
    sources = reg.all_sources()
    assert len(sources) == 38  # 5 AP + 6 Central + 6 Banking + 5 Defence + 11 PSU/Research + 5 Other
    assert reg.get("appsc") is not None
    assert reg.get("isro") is not None
    assert reg.get("ssc") is not None
    assert reg.schedule["daily_time_ist"] == "07:00"


def test_vacancy_upsert_dedupe_and_search(session):
    repo = GovtRepository(session)
    v1 = _sample_vacancy("appsc:101", "Software Engineer", "NOTIF-01")
    v2 = _sample_vacancy("appsc:102", "Junior Assistant", "NOTIF-02")
    v2.min_qualification = QualificationLevel.TWELFTH
    v2.eligibility_status = EligibilityStatus.ELIGIBLE_NOW
    v2.is_technical = False

    new, upd = repo.sync_source_vacancies("appsc", [v1, v2])
    assert (new, upd) == (2, 0)

    # Identical re-sync produces zero updates
    new2, upd2 = repo.sync_source_vacancies("appsc", [v1, v2])
    assert (new2, upd2) == (0, 0)

    # Notification update is detected
    v1_updated = _sample_vacancy("appsc:101", "Software Engineer (Revised)", "NOTIF-01")
    new3, upd3 = repo.sync_source_vacancies("appsc", [v1_updated, v2])
    assert (new3, upd3) == (0, 1)

    # Combined filters
    items, total = repo.search(
        GovtVacancyFilter(
            categories=["ap_govt"],
            eligibility=["eligible_now"],
            education=["12th"],
        )
    )
    assert total == 1
    assert items[0].vacancy_key == "appsc:102"


def test_default_profile_and_tracking(session):
    repo = GovtRepository(session)
    prof = repo.get_profile()
    assert prof.domicile_state == "Andhra Pradesh"
    assert prof.graduation_year == 2027
    assert prof.highest_completed_qualification == QualificationLevel.TWELFTH

    prof.category = "OBC"
    repo.save_profile(prof)
    assert repo.get_profile().category == "OBC"

    repo.upsert_tracking(
        VacancyTrackingState(vacancy_key="appsc:101", saved=True, notes="Check cutoff date")
    )
    tmap = repo.get_tracking_map()
    assert tmap["appsc:101"].saved is True
    assert tmap["appsc:101"].notes == "Check cutoff date"

    repo.record_source_run(
        SourceRunRecord(
            source_id="appsc",
            source_name="APPSC",
            started_at=datetime.now(timezone.utc),
            finished_at=datetime.now(timezone.utc),
            status=SourceFetchStatus.OK,
            vacancies_found=2,
            vacancies_new=2,
        )
    )
    latest = repo.latest_source_runs()
    assert latest["appsc"].status == SourceFetchStatus.OK
    assert latest["appsc"].vacancies_found == 2
