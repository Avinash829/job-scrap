"""Domain entities for Government Jobs Intelligence Portal."""
from __future__ import annotations

import hashlib
from datetime import date, datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.govt.domain.enums import (
    ApplicationStatus,
    EligibilityStatus,
    GovtCategory,
    GovtSector,
    QualificationLevel,
    RelevanceTier,
    SourceFetchStatus,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class SourceConfig(BaseModel):
    """Configuration entry for a single government recruitment portal."""

    id: str
    name: str
    group: str
    url: str
    recruitment_url: str
    category: GovtCategory
    default_sector: GovtSector = GovtSector.OTHER
    organization: str
    location_default: str = "All India"
    interval_hours: int = 24
    enabled: bool = True
    fetch_mode: str = "http"  # http | curl | playwright | rss | api
    timeout_seconds: float = 20.0
    notes: str = ""


class RawGovtNotice(BaseModel):
    """Raw vacancy notice discovered from an adapter prior to enrichment."""

    model_config = ConfigDict(extra="allow")

    source_id: str
    external_id: str
    title: str
    organization: str
    department: str | None = None
    notification_number: str | None = None
    description: str | None = None

    govt_category: GovtCategory | None = None
    sector: GovtSector | None = None
    is_technical: bool | None = None
    recruitment_type: str | None = None
    location: str | None = None
    vacancies_count: int | None = None

    educational_qualifications: list[str] = Field(default_factory=list)
    required_degree: str | None = None
    required_specialization: str | None = None
    min_qualification: QualificationLevel | None = None

    min_age: int | None = None
    max_age: int | None = None
    age_relaxation: str | None = None
    experience_required: str | None = None
    experience_min_years: float | None = None

    salary_pay_level: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None

    opening_date: datetime | None = None
    closing_date: datetime | None = None
    qualification_cutoff_date: datetime | None = None
    final_year_eligible: bool | None = None
    age_cutoff_date: datetime | None = None

    application_fee: str | None = None
    selection_process: str | None = None
    exam_details: str | None = None

    notification_url: str | None = None
    application_url: str | None = None
    pdf_url: str | None = None
    source_website: str | None = None

    posted_date: datetime | None = None
    last_updated_date: datetime | None = None
    raw_payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator(
        "opening_date",
        "closing_date",
        "qualification_cutoff_date",
        "age_cutoff_date",
        "posted_date",
        "last_updated_date",
    )
    @classmethod
    def _tz(cls, v: datetime | None) -> datetime | None:
        return ensure_utc(v)


class EligibilityAssessment(BaseModel):
    status: EligibilityStatus = EligibilityStatus.REQUIRES_VERIFICATION
    reasons: list[str] = Field(default_factory=list)
    missing_info: list[str] = Field(default_factory=list)


class RelevanceAssessment(BaseModel):
    score: float = 0.0
    tier: RelevanceTier = RelevanceTier.LOW
    reasons: list[str] = Field(default_factory=list)


class GovtVacancy(BaseModel):
    """Normalized government job vacancy."""

    id: int | None = None
    vacancy_key: str
    source_id: str
    external_id: str

    title: str
    organization: str
    department: str | None = None
    notification_number: str | None = None
    description: str | None = None

    govt_category: GovtCategory
    sector: GovtSector = GovtSector.OTHER
    is_technical: bool | None = None
    recruitment_type: str | None = None
    location: str | None = None
    vacancies_count: int | None = None

    educational_qualifications: list[str] = Field(default_factory=list)
    required_degree: str | None = None
    required_specialization: str | None = None
    min_qualification: QualificationLevel | None = None

    min_age: int | None = None
    max_age: int | None = None
    age_relaxation: str | None = None
    experience_required: str | None = None
    experience_min_years: float | None = None

    salary_pay_level: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None

    opening_date: datetime | None = None
    closing_date: datetime | None = None
    qualification_cutoff_date: datetime | None = None
    final_year_eligible: bool | None = None
    age_cutoff_date: datetime | None = None

    application_fee: str | None = None
    selection_process: str | None = None
    exam_details: str | None = None

    notification_url: str | None = None
    application_url: str | None = None
    pdf_url: str | None = None
    source_website: str | None = None

    posted_date: datetime | None = None
    last_updated_date: datetime | None = None
    first_discovered_at: datetime = Field(default_factory=utcnow)
    last_discovered_date: datetime = Field(default_factory=utcnow)

    application_status: ApplicationStatus = ApplicationStatus.OPEN
    eligibility_status: EligibilityStatus = EligibilityStatus.REQUIRES_VERIFICATION
    eligibility_reasons: list[str] = Field(default_factory=list)
    eligibility_missing_info: list[str] = Field(default_factory=list)

    relevance_score: float = 0.0
    relevance_tier: RelevanceTier = RelevanceTier.LOW
    relevance_reasons: list[str] = Field(default_factory=list)

    pdf_extracted: bool = False
    pdf_scanned: bool = False
    is_active: bool = True
    content_hash: str = ""

    def compute_content_hash(self) -> str:
        basis = "|".join(
            [
                self.title or "",
                self.organization or "",
                self.notification_number or "",
                str(self.vacancies_count or ""),
                self.required_degree or "",
                str(self.closing_date.isoformat() if self.closing_date else ""),
                self.pdf_url or "",
                self.salary_pay_level or "",
            ]
        )
        return hashlib.sha256(basis.encode("utf-8", "replace")).hexdigest()[:32]


class UserEligibilityProfile(BaseModel):
    """Configurable user eligibility & preference profile."""

    country: str = "India"
    domicile_state: str = "Andhra Pradesh"
    dob: date | None = None
    gender: str | None = None
    category: str | None = None  # General | EWS | OBC | SC | ST | PwBD

    completed_qualifications: list[QualificationLevel] = Field(
        default_factory=lambda: [QualificationLevel.TENTH, QualificationLevel.TWELFTH]
    )
    highest_completed_qualification: QualificationLevel = QualificationLevel.TWELFTH
    current_education: str = "B.Tech CSE - Final Year"
    graduation_year: int = 2027
    engineering_branch: str = "Computer Science and Engineering"
    experience_years: float = 0.0

    preferred_locations: list[str] = Field(
        default_factory=lambda: ["Andhra Pradesh", "All India", "Hyderabad", "Bengaluru", "Remote"]
    )
    preferred_sectors: list[GovtSector] = Field(
        default_factory=lambda: [
            GovtSector.IT_CS,
            GovtSector.SOFTWARE,
            GovtSector.AI_ML,
            GovtSector.DATA_SCIENCE,
            GovtSector.CYBERSECURITY,
            GovtSector.ENGINEERING,
            GovtSector.RESEARCH,
            GovtSector.BANKING,
            GovtSector.ADMINISTRATION,
        ]
    )
    interests: list[str] = Field(
        default_factory=lambda: [
            "Computer Science",
            "Software Development",
            "IT Officer",
            "Scientist / Engineer",
            "AI / ML",
            "Data Science",
            "Technical Officer",
            "Banking",
            "General Graduate Recruitment",
            "12th Pass Recruitment",
            "Administrative Jobs",
        ]
    )
    excluded_categories: list[str] = Field(default_factory=list)


class SourceRunRecord(BaseModel):
    """Per-source scraping run status and audit history."""

    id: int | None = None
    source_id: str
    source_name: str
    started_at: datetime
    finished_at: datetime | None = None
    status: SourceFetchStatus = SourceFetchStatus.ERROR
    vacancies_found: int = 0
    vacancies_new: int = 0
    vacancies_updated: int = 0
    error_message: str | None = None
    http_status: int | None = None
    duration_seconds: float | None = None


class VacancyTrackingState(BaseModel):
    """User tracking flags & notes for a government vacancy."""

    vacancy_key: str
    saved: bool = False
    interested: bool = False
    not_interested: bool = False
    applied: bool = False
    not_eligible: bool = False
    notes: str = ""
    updated_at: datetime = Field(default_factory=utcnow)
