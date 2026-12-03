"""API integration tests for /api/v1/govt endpoints."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.govt.db.repository import GovtRepository
from app.govt.domain.entities import GovtVacancy
from app.govt.domain.enums import (
    ApplicationStatus,
    EligibilityStatus,
    GovtCategory,
    GovtSector,
    QualificationLevel,
    RelevanceTier,
)
from app.main import app


def test_govt_api_endpoints(session):
    repo = GovtRepository(session)
    now = datetime.now(timezone.utc)
    repo.sync_source_vacancies(
        "isro",
        [
            GovtVacancy(
                vacancy_key="isro:sc-cs-2026",
                source_id="isro",
                external_id="sc-cs-2026",
                title="Scientist/Engineer SC (Computer Science)",
                organization="ISRO",
                govt_category=GovtCategory.CENTRAL_GOVT,
                sector=GovtSector.IT_CS,
                is_technical=True,
                location="Bengaluru / All India",
                min_qualification=QualificationLevel.BTECH,
                required_specialization="Computer Science",
                closing_date=now + timedelta(days=12),
                application_status=ApplicationStatus.OPEN,
                eligibility_status=EligibilityStatus.POTENTIALLY_ELIGIBLE,
                relevance_score=88.0,
                relevance_tier=RelevanceTier.HIGH,
            )
        ],
    )
    session.commit()

    client = TestClient(app)

    r_jobs = client.get("/api/v1/govt/jobs", params={"sector": "it_cs"})
    assert r_jobs.status_code == 200
    body = r_jobs.json()
    assert body["total"] >= 1
    assert any(x["vacancy_key"] == "isro:sc-cs-2026" for x in body["items"])

    r_detail = client.get("/api/v1/govt/jobs/isro:sc-cs-2026")
    assert r_detail.status_code == 200
    assert r_detail.json()["organization"] == "ISRO"

    r_stats = client.get("/api/v1/govt/stats")
    assert r_stats.status_code == 200
    assert "total_discovered" in r_stats.json()

    r_sources = client.get("/api/v1/govt/sources")
    assert r_sources.status_code == 200
    assert len(r_sources.json()["sources"]) == 38

    r_prof = client.get("/api/v1/govt/profile")
    assert r_prof.status_code == 200
    assert r_prof.json()["graduation_year"] == 2027

    r_track = client.put(
        "/api/v1/govt/tracking/isro:sc-cs-2026",
        json={"saved": True, "notes": "Verify cutoff date"},
    )
    assert r_track.status_code == 200
    assert r_track.json()["saved"] is True
