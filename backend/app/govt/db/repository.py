"""Data access repository for Government Jobs Intelligence Portal."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app.govt.db.models import (
    GovtPdfCacheRow,
    GovtProfileRow,
    GovtSourceRunRow,
    GovtTrackingRow,
    GovtVacancyRow,
)
from app.govt.domain.entities import (
    GovtVacancy,
    SourceRunRecord,
    UserEligibilityProfile,
    VacancyTrackingState,
    ensure_utc,
    utcnow,
)
from app.govt.domain.enums import (
    ApplicationStatus,
    EligibilityStatus,
    GovtCategory,
    GovtSector,
    QualificationLevel,
    RelevanceTier,
    SourceFetchStatus,
)


@dataclass(slots=True)
class GovtVacancyFilter:
    categories: list[str] | None = None
    sectors: list[str] | None = None
    education: list[str] | None = None
    eligibility: list[str] | None = None
    application_status: list[str] | None = None
    location: str | None = None
    organization: str | None = None
    branch: str | None = None
    recruitment_type: str | None = None
    salary_min: int | None = None
    max_age_limit: int | None = None
    max_experience_years: float | None = None
    closing_within_days: int | None = None
    technical_only: bool | None = None
    query: str | None = None
    saved_only: bool = False
    hide_not_interested: bool = False
    active_only: bool = True
    order_by: str = "recently_discovered"  # recently_discovered | recently_posted | deadline | salary | relevance
    limit: int = 40
    offset: int = 0


def _loads(raw: str | None, default):
    if not raw:
        return default
    try:
        return json.loads(raw)
    except ValueError:
        return default


def row_to_vacancy(row: GovtVacancyRow) -> GovtVacancy:
    return GovtVacancy(
        id=row.id,
        vacancy_key=row.vacancy_key,
        source_id=row.source_id,
        external_id=row.external_id,
        title=row.title,
        organization=row.organization,
        department=row.department,
        notification_number=row.notification_number,
        description=row.description,
        govt_category=GovtCategory(row.govt_category),
        sector=GovtSector(row.sector),
        is_technical=row.is_technical,
        recruitment_type=row.recruitment_type,
        location=row.location,
        vacancies_count=row.vacancies_count,
        educational_qualifications=_loads(row.educational_qualifications, []),
        required_degree=row.required_degree,
        required_specialization=row.required_specialization,
        min_qualification=QualificationLevel(row.min_qualification) if row.min_qualification else None,
        min_age=row.min_age,
        max_age=row.max_age,
        age_relaxation=row.age_relaxation,
        experience_required=row.experience_required,
        experience_min_years=row.experience_min_years,
        salary_pay_level=row.salary_pay_level,
        salary_min=row.salary_min,
        salary_max=row.salary_max,
        opening_date=ensure_utc(row.opening_date),
        closing_date=ensure_utc(row.closing_date),
        qualification_cutoff_date=ensure_utc(row.qualification_cutoff_date),
        final_year_eligible=row.final_year_eligible,
        age_cutoff_date=ensure_utc(row.age_cutoff_date),
        application_fee=row.application_fee,
        selection_process=row.selection_process,
        exam_details=row.exam_details,
        notification_url=row.notification_url,
        application_url=row.application_url,
        pdf_url=row.pdf_url,
        source_website=row.source_website,
        posted_date=ensure_utc(row.posted_date),
        last_updated_date=ensure_utc(row.last_updated_date),
        first_discovered_at=ensure_utc(row.first_discovered_at) or utcnow(),
        last_discovered_date=ensure_utc(row.last_discovered_date) or utcnow(),
        application_status=ApplicationStatus(row.application_status),
        eligibility_status=EligibilityStatus(row.eligibility_status),
        eligibility_reasons=_loads(row.eligibility_reasons, []),
        eligibility_missing_info=_loads(row.eligibility_missing_info, []),
        relevance_score=row.relevance_score,
        relevance_tier=RelevanceTier(row.relevance_tier),
        relevance_reasons=_loads(row.relevance_reasons, []),
        pdf_extracted=row.pdf_extracted,
        pdf_scanned=row.pdf_scanned,
        is_active=row.is_active,
        content_hash=row.content_hash,
    )


def vacancy_to_dict(v: GovtVacancy) -> dict:
    return {
        "vacancy_key": v.vacancy_key,
        "source_id": v.source_id,
        "external_id": v.external_id,
        "title": v.title,
        "organization": v.organization,
        "department": v.department,
        "notification_number": v.notification_number,
        "description": v.description,
        "govt_category": v.govt_category.value,
        "sector": v.sector.value,
        "is_technical": v.is_technical,
        "recruitment_type": v.recruitment_type,
        "location": v.location,
        "vacancies_count": v.vacancies_count,
        "educational_qualifications": json.dumps(v.educational_qualifications),
        "required_degree": v.required_degree,
        "required_specialization": v.required_specialization,
        "min_qualification": v.min_qualification.value if v.min_qualification else None,
        "min_age": v.min_age,
        "max_age": v.max_age,
        "age_relaxation": v.age_relaxation,
        "experience_required": v.experience_required,
        "experience_min_years": v.experience_min_years,
        "salary_pay_level": v.salary_pay_level,
        "salary_min": v.salary_min,
        "salary_max": v.salary_max,
        "opening_date": v.opening_date,
        "closing_date": v.closing_date,
        "qualification_cutoff_date": v.qualification_cutoff_date,
        "final_year_eligible": v.final_year_eligible,
        "age_cutoff_date": v.age_cutoff_date,
        "application_fee": v.application_fee,
        "selection_process": v.selection_process,
        "exam_details": v.exam_details,
        "notification_url": v.notification_url,
        "application_url": v.application_url,
        "pdf_url": v.pdf_url,
        "source_website": v.source_website,
        "posted_date": v.posted_date,
        "last_updated_date": v.last_updated_date,
        "first_discovered_at": v.first_discovered_at,
        "last_discovered_date": v.last_discovered_date,
        "application_status": v.application_status.value,
        "eligibility_status": v.eligibility_status.value,
        "eligibility_reasons": json.dumps(v.eligibility_reasons),
        "eligibility_missing_info": json.dumps(v.eligibility_missing_info),
        "relevance_score": v.relevance_score,
        "relevance_tier": v.relevance_tier.value,
        "relevance_reasons": json.dumps(v.relevance_reasons),
        "pdf_extracted": v.pdf_extracted,
        "pdf_scanned": v.pdf_scanned,
        "is_active": v.is_active,
        "content_hash": v.content_hash or v.compute_content_hash(),
    }


class GovtRepository:
    def __init__(self, session: Session) -> None:
        self.s = session

    # ------------------------------------------------------------- vacancies

    def sync_source_vacancies(
        self, source_id: str, vacancies: list[GovtVacancy], mark_missing_inactive: bool = False
    ) -> tuple[int, int]:
        """Upsert vacancies for a source; detects new notifications and updates."""
        now = utcnow()
        existing_rows = {
            r.vacancy_key: r
            for r in self.s.scalars(select(GovtVacancyRow).where(GovtVacancyRow.source_id == source_id)).all()
        }
        # Also detect cross-source duplicates by notification_number + organization if present
        new_count = 0
        updated_count = 0
        seen_keys: set[str] = set()

        for v in vacancies:
            v.content_hash = v.compute_content_hash()
            seen_keys.add(v.vacancy_key)
            row = existing_rows.get(v.vacancy_key)
            if row is None:
                # Check if notification_number + organization matches another existing key
                if v.notification_number:
                    dup = self.s.scalar(
                        select(GovtVacancyRow).where(
                            GovtVacancyRow.notification_number == v.notification_number,
                            func.lower(GovtVacancyRow.organization) == v.organization.lower(),
                        )
                    )
                    if dup is not None:
                        continue
                data = vacancy_to_dict(v)
                self.s.add(GovtVacancyRow(**data))
                new_count += 1
            else:
                row.last_discovered_date = now
                if row.content_hash != v.content_hash or row.eligibility_status != v.eligibility_status.value or row.application_status != v.application_status.value:
                    data = vacancy_to_dict(v)
                    for k, val in data.items():
                        if k not in ("vacancy_key", "first_discovered_at"):
                            setattr(row, k, val)
                    row.last_updated_date = v.last_updated_date or now
                    updated_count += 1

        if mark_missing_inactive:
            for key, row in existing_rows.items():
                if key not in seen_keys and row.is_active:
                    row.application_status = ApplicationStatus.CLOSED.value

        self.s.flush()
        return new_count, updated_count

    def search(self, f: GovtVacancyFilter) -> tuple[list[GovtVacancy], int]:
        stmt = select(GovtVacancyRow)
        conds = []

        if f.active_only:
            conds.append(GovtVacancyRow.is_active.is_(True))
        if f.categories:
            conds.append(GovtVacancyRow.govt_category.in_(f.categories))
        if f.sectors:
            conds.append(GovtVacancyRow.sector.in_(f.sectors))
        if f.eligibility:
            conds.append(GovtVacancyRow.eligibility_status.in_(f.eligibility))
        if f.application_status:
            conds.append(GovtVacancyRow.application_status.in_(f.application_status))
        if f.education:
            edu_conds = [GovtVacancyRow.min_qualification.in_(f.education)]
            for ed in f.education:
                edu_conds.append(func.lower(GovtVacancyRow.educational_qualifications).like(f"%{ed.lower()}%"))
            conds.append(or_(*edu_conds))
        if f.location:
            conds.append(func.lower(GovtVacancyRow.location).like(f"%{f.location.lower()}%"))
        if f.organization:
            conds.append(func.lower(GovtVacancyRow.organization).like(f"%{f.organization.lower()}%"))
        if f.branch:
            b = f"%{f.branch.lower()}%"
            conds.append(
                or_(
                    func.lower(GovtVacancyRow.required_specialization).like(b),
                    func.lower(GovtVacancyRow.title).like(b),
                    func.lower(GovtVacancyRow.description).like(b),
                )
            )
        if f.recruitment_type:
            conds.append(func.lower(GovtVacancyRow.recruitment_type).like(f"%{f.recruitment_type.lower()}%"))
        if f.salary_min is not None:
            conds.append(GovtVacancyRow.salary_min >= f.salary_min)
        if f.max_age_limit is not None:
            conds.append(or_(GovtVacancyRow.max_age.is_(None), GovtVacancyRow.max_age >= f.max_age_limit))
        if f.max_experience_years is not None:
            conds.append(
                or_(
                    GovtVacancyRow.experience_min_years.is_(None),
                    GovtVacancyRow.experience_min_years <= f.max_experience_years,
                )
            )
        if f.closing_within_days is not None:
            now = utcnow()
            cutoff = now + timedelta(days=f.closing_within_days)
            conds.append(GovtVacancyRow.closing_date.is_not(None))
            conds.append(GovtVacancyRow.closing_date >= now)
            conds.append(GovtVacancyRow.closing_date <= cutoff)
        if f.technical_only is not None:
            conds.append(GovtVacancyRow.is_technical.is_(f.technical_only))
        if f.query:
            q = f"%{f.query.lower()}%"
            conds.append(
                or_(
                    func.lower(GovtVacancyRow.title).like(q),
                    func.lower(GovtVacancyRow.organization).like(q),
                    func.lower(GovtVacancyRow.department).like(q),
                    func.lower(GovtVacancyRow.notification_number).like(q),
                    func.lower(GovtVacancyRow.location).like(q),
                    func.lower(GovtVacancyRow.required_specialization).like(q),
                )
            )
        if f.saved_only:
            saved_keys = select(GovtTrackingRow.vacancy_key).where(GovtTrackingRow.saved.is_(True))
            conds.append(GovtVacancyRow.vacancy_key.in_(saved_keys))
        if f.hide_not_interested:
            hidden_keys = select(GovtTrackingRow.vacancy_key).where(GovtTrackingRow.not_interested.is_(True))
            conds.append(~GovtVacancyRow.vacancy_key.in_(hidden_keys))

        if conds:
            stmt = stmt.where(*conds)

        total = self.s.scalar(select(func.count()).select_from(stmt.subquery())) or 0

        if f.order_by == "relevance":
            stmt = stmt.order_by(desc(GovtVacancyRow.relevance_score), desc(GovtVacancyRow.first_discovered_at))
        elif f.order_by == "deadline":
            stmt = stmt.order_by(GovtVacancyRow.closing_date.asc().nulls_last(), desc(GovtVacancyRow.relevance_score))
        elif f.order_by == "salary":
            stmt = stmt.order_by(GovtVacancyRow.salary_min.desc().nulls_last(), desc(GovtVacancyRow.relevance_score))
        elif f.order_by == "recently_posted":
            stmt = stmt.order_by(
                func.coalesce(GovtVacancyRow.posted_date, GovtVacancyRow.first_discovered_at).desc()
            )
        else:
            stmt = stmt.order_by(desc(GovtVacancyRow.first_discovered_at), desc(GovtVacancyRow.relevance_score))

        rows = self.s.scalars(stmt.limit(f.limit).offset(f.offset)).all()
        return [row_to_vacancy(r) for r in rows], total

    def get_by_key(self, vacancy_key: str) -> GovtVacancy | None:
        row = self.s.scalar(select(GovtVacancyRow).where(GovtVacancyRow.vacancy_key == vacancy_key))
        return row_to_vacancy(row) if row else None

    def all_vacancies(self) -> list[GovtVacancy]:
        rows = self.s.scalars(select(GovtVacancyRow).where(GovtVacancyRow.is_active.is_(True))).all()
        return [row_to_vacancy(r) for r in rows]

    def update_evaluations(self, vacancies: list[GovtVacancy]) -> None:
        for v in vacancies:
            row = self.s.scalar(select(GovtVacancyRow).where(GovtVacancyRow.vacancy_key == v.vacancy_key))
            if row is None:
                continue
            row.application_status = v.application_status.value
            row.eligibility_status = v.eligibility_status.value
            row.eligibility_reasons = json.dumps(v.eligibility_reasons)
            row.eligibility_missing_info = json.dumps(v.eligibility_missing_info)
            row.relevance_score = v.relevance_score
            row.relevance_tier = v.relevance_tier.value
            row.relevance_reasons = json.dumps(v.relevance_reasons)
        self.s.flush()

    def stats(self) -> dict:
        now = utcnow()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        closing_limit = now + timedelta(days=7)

        total = self.s.scalar(select(func.count(GovtVacancyRow.id)).where(GovtVacancyRow.is_active.is_(True))) or 0
        new_today = self.s.scalar(
            select(func.count(GovtVacancyRow.id)).where(
                GovtVacancyRow.is_active.is_(True),
                GovtVacancyRow.first_discovered_at >= today_start,
            )
        ) or 0
        open_count = self.s.scalar(
            select(func.count(GovtVacancyRow.id)).where(
                GovtVacancyRow.is_active.is_(True),
                GovtVacancyRow.application_status.in_(["open", "closing_soon"]),
            )
        ) or 0
        eligible_now = self.s.scalar(
            select(func.count(GovtVacancyRow.id)).where(
                GovtVacancyRow.is_active.is_(True),
                GovtVacancyRow.eligibility_status == "eligible_now",
            )
        ) or 0
        potentially_eligible = self.s.scalar(
            select(func.count(GovtVacancyRow.id)).where(
                GovtVacancyRow.is_active.is_(True),
                GovtVacancyRow.eligibility_status == "potentially_eligible",
            )
        ) or 0
        closing_soon = self.s.scalar(
            select(func.count(GovtVacancyRow.id)).where(
                GovtVacancyRow.is_active.is_(True),
                or_(
                    GovtVacancyRow.application_status == "closing_soon",
                    (GovtVacancyRow.closing_date.is_not(None))
                    & (GovtVacancyRow.closing_date >= now)
                    & (GovtVacancyRow.closing_date <= closing_limit),
                ),
            )
        ) or 0
        saved = self.s.scalar(select(func.count(GovtTrackingRow.vacancy_key)).where(GovtTrackingRow.saved.is_(True))) or 0

        return {
            "total_discovered": total,
            "new_today": new_today,
            "applications_open": open_count,
            "eligible_now": eligible_now,
            "potentially_eligible": potentially_eligible,
            "closing_soon": closing_soon,
            "saved_jobs": saved,
        }

    # ------------------------------------------------------------ source runs

    def record_source_run(self, run: SourceRunRecord) -> None:
        self.s.add(
            GovtSourceRunRow(
                source_id=run.source_id,
                source_name=run.source_name,
                started_at=run.started_at,
                finished_at=run.finished_at,
                status=run.status.value,
                vacancies_found=run.vacancies_found,
                vacancies_new=run.vacancies_new,
                vacancies_updated=run.vacancies_updated,
                error_message=run.error_message,
                http_status=run.http_status,
                duration_seconds=run.duration_seconds,
            )
        )
        self.s.flush()

    def latest_source_runs(self) -> dict[str, SourceRunRecord]:
        subq = (
            select(GovtSourceRunRow.source_id, func.max(GovtSourceRunRow.id).label("max_id"))
            .group_by(GovtSourceRunRow.source_id)
            .subquery()
        )
        rows = self.s.scalars(
            select(GovtSourceRunRow).join(subq, GovtSourceRunRow.id == subq.c.max_id)
        ).all()
        return {
            r.source_id: SourceRunRecord(
                id=r.id,
                source_id=r.source_id,
                source_name=r.source_name,
                started_at=ensure_utc(r.started_at) or utcnow(),
                finished_at=ensure_utc(r.finished_at),
                status=SourceFetchStatus(r.status),
                vacancies_found=r.vacancies_found,
                vacancies_new=r.vacancies_new,
                vacancies_updated=r.vacancies_updated,
                error_message=r.error_message,
                http_status=r.http_status,
                duration_seconds=r.duration_seconds,
            )
            for r in rows
        }

    def source_run_history(self, source_id: str | None = None, limit: int = 50) -> list[SourceRunRecord]:
        stmt = select(GovtSourceRunRow)
        if source_id:
            stmt = stmt.where(GovtSourceRunRow.source_id == source_id)
        rows = self.s.scalars(stmt.order_by(desc(GovtSourceRunRow.id)).limit(limit)).all()
        return [
            SourceRunRecord(
                id=r.id,
                source_id=r.source_id,
                source_name=r.source_name,
                started_at=ensure_utc(r.started_at) or utcnow(),
                finished_at=ensure_utc(r.finished_at),
                status=SourceFetchStatus(r.status),
                vacancies_found=r.vacancies_found,
                vacancies_new=r.vacancies_new,
                vacancies_updated=r.vacancies_updated,
                error_message=r.error_message,
                http_status=r.http_status,
                duration_seconds=r.duration_seconds,
            )
            for r in rows
        ]

    # --------------------------------------------------------------- pdf cache

    def get_pdf_cache(self, pdf_url: str) -> dict | None:
        url_hash = hashlib.sha256(pdf_url.encode("utf-8", "replace")).hexdigest()
        row = self.s.get(GovtPdfCacheRow, url_hash)
        if not row:
            return None
        return {
            "pdf_url": row.pdf_url,
            "content_sha256": row.content_sha256,
            "text_excerpt": row.text_excerpt,
            "extracted": _loads(row.extracted_json, {}),
            "is_scanned": row.is_scanned,
        }

    def save_pdf_cache(
        self,
        pdf_url: str,
        content_sha256: str,
        text_excerpt: str,
        extracted: dict,
        is_scanned: bool,
    ) -> None:
        url_hash = hashlib.sha256(pdf_url.encode("utf-8", "replace")).hexdigest()
        row = self.s.get(GovtPdfCacheRow, url_hash)
        now = utcnow()
        if row is None:
            self.s.add(
                GovtPdfCacheRow(
                    url_hash=url_hash,
                    pdf_url=pdf_url,
                    content_sha256=content_sha256,
                    text_excerpt=text_excerpt[:25000],
                    extracted_json=json.dumps(extracted, default=str),
                    is_scanned=is_scanned,
                    fetched_at=now,
                )
            )
        else:
            row.content_sha256 = content_sha256
            row.text_excerpt = text_excerpt[:25000]
            row.extracted_json = json.dumps(extracted, default=str)
            row.is_scanned = is_scanned
            row.fetched_at = now
        self.s.flush()

    # ----------------------------------------------------------------- profile

    def get_profile(self) -> UserEligibilityProfile:
        row = self.s.get(GovtProfileRow, 1)
        if row is None:
            default = UserEligibilityProfile()
            self.save_profile(default)
            return default
        return UserEligibilityProfile(
            country=row.country,
            domicile_state=row.domicile_state,
            dob=row.dob,
            gender=row.gender,
            category=row.category,
            completed_qualifications=[QualificationLevel(q) for q in _loads(row.completed_qualifications, ["10th", "12th"])],
            highest_completed_qualification=QualificationLevel(row.highest_completed_qualification),
            current_education=row.current_education,
            graduation_year=row.graduation_year,
            engineering_branch=row.engineering_branch,
            experience_years=row.experience_years,
            preferred_locations=_loads(row.preferred_locations, []),
            preferred_sectors=[GovtSector(s) for s in _loads(row.preferred_sectors, [])],
            interests=_loads(row.interests, []),
            excluded_categories=_loads(row.excluded_categories, []),
        )

    def save_profile(self, profile: UserEligibilityProfile) -> UserEligibilityProfile:
        row = self.s.get(GovtProfileRow, 1)
        now = utcnow()
        if row is None:
            row = GovtProfileRow(id=1, updated_at=now)
            self.s.add(row)
        row.country = profile.country
        row.domicile_state = profile.domicile_state
        row.dob = profile.dob
        row.gender = profile.gender
        row.category = profile.category
        row.completed_qualifications = json.dumps([q.value for q in profile.completed_qualifications])
        row.highest_completed_qualification = profile.highest_completed_qualification.value
        row.current_education = profile.current_education
        row.graduation_year = profile.graduation_year
        row.engineering_branch = profile.engineering_branch
        row.experience_years = profile.experience_years
        row.preferred_locations = json.dumps(profile.preferred_locations)
        row.preferred_sectors = json.dumps([s.value for s in profile.preferred_sectors])
        row.interests = json.dumps(profile.interests)
        row.excluded_categories = json.dumps(profile.excluded_categories)
        row.updated_at = now
        self.s.flush()
        return profile

    # ---------------------------------------------------------------- tracking

    def get_tracking_map(self) -> dict[str, VacancyTrackingState]:
        rows = self.s.scalars(select(GovtTrackingRow)).all()
        return {
            r.vacancy_key: VacancyTrackingState(
                vacancy_key=r.vacancy_key,
                saved=r.saved,
                interested=r.interested,
                not_interested=r.not_interested,
                applied=r.applied,
                not_eligible=r.not_eligible,
                notes=r.notes,
                updated_at=ensure_utc(r.updated_at) or utcnow(),
            )
            for r in rows
        }

    def upsert_tracking(self, state: VacancyTrackingState) -> VacancyTrackingState:
        row = self.s.get(GovtTrackingRow, state.vacancy_key)
        now = utcnow()
        if row is None:
            row = GovtTrackingRow(vacancy_key=state.vacancy_key, updated_at=now)
            self.s.add(row)
        row.saved = state.saved
        row.interested = state.interested
        row.not_interested = state.not_interested
        row.applied = state.applied
        row.not_eligible = state.not_eligible
        row.notes = state.notes
        row.updated_at = now
        self.s.flush()
        state.updated_at = now
        return state
