"""SQLAlchemy ORM models for Government Jobs Intelligence Portal."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.models import Base


class GovtVacancyRow(Base):
    __tablename__ = "govt_vacancies"
    __table_args__ = (
        UniqueConstraint("vacancy_key", name="uq_govt_vacancy_key"),
        Index("ix_govt_active_cat_sector", "is_active", "govt_category", "sector"),
        Index("ix_govt_elig_status", "is_active", "eligibility_status", "application_status"),
        Index("ix_govt_closing_date", "closing_date"),
        Index("ix_govt_source_ext", "source_id", "external_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vacancy_key: Mapped[str] = mapped_column(String(256), index=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    external_id: Mapped[str] = mapped_column(String(256))

    title: Mapped[str] = mapped_column(Text)
    organization: Mapped[str] = mapped_column(Text, index=True)
    department: Mapped[str | None] = mapped_column(Text, nullable=True)
    notification_number: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    govt_category: Mapped[str] = mapped_column(String(32), index=True)
    sector: Mapped[str] = mapped_column(String(32), index=True)
    is_technical: Mapped[bool | None] = mapped_column(Boolean, nullable=True, index=True)
    recruitment_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    location: Mapped[str | None] = mapped_column(Text, nullable=True)
    vacancies_count: Mapped[int | None] = mapped_column(Integer, nullable=True)

    educational_qualifications: Mapped[str] = mapped_column(Text, default="[]")
    required_degree: Mapped[str | None] = mapped_column(Text, nullable=True)
    required_specialization: Mapped[str | None] = mapped_column(Text, nullable=True)
    min_qualification: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)

    min_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age_relaxation: Mapped[str | None] = mapped_column(Text, nullable=True)
    experience_required: Mapped[str | None] = mapped_column(Text, nullable=True)
    experience_min_years: Mapped[float | None] = mapped_column(Float, nullable=True)

    salary_pay_level: Mapped[str | None] = mapped_column(Text, nullable=True)
    salary_min: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    salary_max: Mapped[int | None] = mapped_column(Integer, nullable=True)

    opening_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closing_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    qualification_cutoff_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    final_year_eligible: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    age_cutoff_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    application_fee: Mapped[str | None] = mapped_column(Text, nullable=True)
    selection_process: Mapped[str | None] = mapped_column(Text, nullable=True)
    exam_details: Mapped[str | None] = mapped_column(Text, nullable=True)

    notification_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    application_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    pdf_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_website: Mapped[str | None] = mapped_column(Text, nullable=True)

    posted_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    last_updated_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    first_discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    last_discovered_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    application_status: Mapped[str] = mapped_column(String(32), default="open", index=True)
    eligibility_status: Mapped[str] = mapped_column(String(32), default="requires_verification", index=True)
    eligibility_reasons: Mapped[str] = mapped_column(Text, default="[]")
    eligibility_missing_info: Mapped[str] = mapped_column(Text, default="[]")

    relevance_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)
    relevance_tier: Mapped[str] = mapped_column(String(16), default="low")
    relevance_reasons: Mapped[str] = mapped_column(Text, default="[]")

    pdf_extracted: Mapped[bool] = mapped_column(Boolean, default=False)
    pdf_scanned: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    content_hash: Mapped[str] = mapped_column(String(64), default="")


class GovtSourceRunRow(Base):
    __tablename__ = "govt_source_runs"
    __table_args__ = (Index("ix_govt_runs_source_started", "source_id", "started_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    source_name: Mapped[str] = mapped_column(String(128))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32))
    vacancies_found: Mapped[int] = mapped_column(Integer, default=0)
    vacancies_new: Mapped[int] = mapped_column(Integer, default=0)
    vacancies_updated: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)


class GovtPdfCacheRow(Base):
    """Caches parsed PDF text & fields by URL hash so PDFs aren't re-fetched every day."""

    __tablename__ = "govt_pdf_cache"

    url_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    pdf_url: Mapped[str] = mapped_column(Text)
    content_sha256: Mapped[str] = mapped_column(String(64), default="")
    text_excerpt: Mapped[str] = mapped_column(Text, default="")
    extracted_json: Mapped[str] = mapped_column(Text, default="{}")
    is_scanned: Mapped[bool] = mapped_column(Boolean, default=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class GovtProfileRow(Base):
    """Configurable personal eligibility profile (singleton row id=1)."""

    __tablename__ = "govt_profile"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    country: Mapped[str] = mapped_column(String(64), default="India")
    domicile_state: Mapped[str] = mapped_column(String(64), default="Andhra Pradesh")
    dob: Mapped[date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(32), nullable=True)
    category: Mapped[str | None] = mapped_column(String(32), nullable=True)

    completed_qualifications: Mapped[str] = mapped_column(Text, default='["10th", "12th"]')
    highest_completed_qualification: Mapped[str] = mapped_column(String(32), default="12th")
    current_education: Mapped[str] = mapped_column(String(128), default="B.Tech CSE - Final Year")
    graduation_year: Mapped[int] = mapped_column(Integer, default=2027)
    engineering_branch: Mapped[str] = mapped_column(String(128), default="Computer Science and Engineering")
    experience_years: Mapped[float] = mapped_column(Float, default=0.0)

    preferred_locations: Mapped[str] = mapped_column(Text, default="[]")
    preferred_sectors: Mapped[str] = mapped_column(Text, default="[]")
    interests: Mapped[str] = mapped_column(Text, default="[]")
    excluded_categories: Mapped[str] = mapped_column(Text, default="[]")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class GovtTrackingRow(Base):
    """User tracking actions and personal notes per vacancy."""

    __tablename__ = "govt_tracking"

    vacancy_key: Mapped[str] = mapped_column(String(256), primary_key=True)
    saved: Mapped[bool] = mapped_column(Boolean, default=False)
    interested: Mapped[bool] = mapped_column(Boolean, default=False)
    not_interested: Mapped[bool] = mapped_column(Boolean, default=False)
    applied: Mapped[bool] = mapped_column(Boolean, default=False)
    not_eligible: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
