"""Orchestrator for Government Job discovery, PDF enrichment, evaluation, and storage."""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

from app.db.session import session_scope
from app.govt.adapters.registry import build_adapter
from app.govt.core.registry import get_govt_registry
from app.govt.db.repository import GovtRepository
from app.govt.domain.entities import (
    GovtVacancy,
    RawGovtNotice,
    SourceConfig,
    SourceRunRecord,
    UserEligibilityProfile,
    utcnow,
)
from app.govt.domain.enums import (
    GovtCategory,
    GovtSector,
    SourceFetchStatus,
)
from app.govt.eligibility.evaluator import compute_application_status, evaluate_eligibility
from app.govt.eligibility.scorer import score_vacancy
from app.govt.pdf.extractor import fetch_and_parse_pdf, parse_notification_fields

log = logging.getLogger(__name__)


@dataclass
class GovtIngestResult:
    runs: list[SourceRunRecord] = field(default_factory=list)
    total_found: int = 0
    total_new: int = 0
    total_updated: int = 0


def _merge_fields(notice: RawGovtNotice, pdf_fields: dict, is_scanned: bool, pdf_parsed: bool) -> GovtVacancy:
    """Merge RawGovtNotice + parsed HTML/PDF fields cleanly without inventing values."""
    inline_fields = parse_notification_fields(
        f"{notice.title}\n{notice.description or ''}"
    )
    merged = {**inline_fields, **pdf_fields}

    now = utcnow()
    opening = notice.opening_date or merged.get("opening_date")
    closing = notice.closing_date or merged.get("closing_date")

    vacancy = GovtVacancy(
        vacancy_key=f"{notice.source_id}:{notice.external_id}",
        source_id=notice.source_id,
        external_id=notice.external_id,
        title=notice.title,
        organization=notice.organization,
        department=notice.department,
        notification_number=notice.notification_number or merged.get("notification_number"),
        description=notice.description,
        govt_category=notice.govt_category or GovtCategory.CENTRAL_GOVT,
        sector=notice.sector or GovtSector.OTHER,
        is_technical=notice.is_technical,
        recruitment_type=notice.recruitment_type,
        location=notice.location,
        vacancies_count=notice.vacancies_count or merged.get("vacancies_count"),
        educational_qualifications=notice.educational_qualifications or merged.get("educational_qualifications") or [],
        required_degree=notice.required_degree or merged.get("required_degree"),
        required_specialization=notice.required_specialization or merged.get("required_specialization"),
        min_qualification=notice.min_qualification or merged.get("min_qualification"),
        min_age=notice.min_age or merged.get("min_age"),
        max_age=notice.max_age or merged.get("max_age"),
        age_relaxation=notice.age_relaxation or merged.get("age_relaxation"),
        experience_required=notice.experience_required or merged.get("experience_required"),
        experience_min_years=(
            notice.experience_min_years
            if notice.experience_min_years is not None
            else merged.get("experience_min_years")
        ),
        salary_pay_level=notice.salary_pay_level or merged.get("salary_pay_level"),
        salary_min=notice.salary_min or merged.get("salary_min"),
        salary_max=notice.salary_max or merged.get("salary_max"),
        opening_date=opening,
        closing_date=closing,
        qualification_cutoff_date=notice.qualification_cutoff_date or merged.get("qualification_cutoff_date"),
        final_year_eligible=(
            notice.final_year_eligible
            if notice.final_year_eligible is not None
            else merged.get("final_year_eligible")
        ),
        age_cutoff_date=notice.age_cutoff_date or merged.get("age_cutoff_date"),
        application_fee=notice.application_fee or merged.get("application_fee"),
        selection_process=notice.selection_process or merged.get("selection_process"),
        exam_details=notice.exam_details,
        notification_url=notice.notification_url,
        application_url=notice.application_url or notice.notification_url,
        pdf_url=notice.pdf_url,
        source_website=notice.source_website,
        posted_date=notice.posted_date,
        last_updated_date=notice.last_updated_date or now,
        first_discovered_at=now,
        last_discovered_date=now,
        application_status=compute_application_status(opening, closing, now),
        pdf_extracted=pdf_parsed,
        pdf_scanned=is_scanned,
    )
    vacancy.content_hash = vacancy.compute_content_hash()
    return vacancy


def evaluate_vacancy(vacancy: GovtVacancy, profile: UserEligibilityProfile) -> GovtVacancy:
    """Evaluate eligibility and rule-based relevance for one vacancy."""
    vacancy.application_status = compute_application_status(
        vacancy.opening_date, vacancy.closing_date
    )
    elig = evaluate_eligibility(vacancy, profile)
    vacancy.eligibility_status = elig.status
    vacancy.eligibility_reasons = elig.reasons
    vacancy.eligibility_missing_info = elig.missing_info

    rel = score_vacancy(vacancy, profile)
    vacancy.relevance_score = rel.score
    vacancy.relevance_tier = rel.tier
    vacancy.relevance_reasons = rel.reasons
    return vacancy


class GovtIngestPipeline:
    """Runs scraping, PDF enrichment (with DB caching), evaluation, and storage."""

    def __init__(self, enrich_pdfs: bool = True, max_pdfs_per_source: int = 8) -> None:
        self.enrich_pdfs = enrich_pdfs
        self.max_pdfs_per_source = max_pdfs_per_source

    async def _enrich_notice(self, notice: RawGovtNotice, repo: GovtRepository | None = None) -> tuple[dict, bool, bool]:
        if not self.enrich_pdfs or not notice.pdf_url:
            return {}, False, False

        if repo is not None:
            cached = repo.get_pdf_cache(notice.pdf_url)
            if cached is not None:
                return cached["extracted"], cached["is_scanned"], bool(cached["text_excerpt"])

        excerpt, fields, is_scanned, sha = await fetch_and_parse_pdf(notice.pdf_url)
        if sha:
            with session_scope() as s:
                GovtRepository(s).save_pdf_cache(
                    notice.pdf_url, sha, excerpt, fields, is_scanned
                )
        return fields, is_scanned, bool(excerpt)

    async def run_sources(
        self,
        source_ids: list[str] | None = None,
        concurrency: int = 4,
    ) -> GovtIngestResult:
        reg = get_govt_registry()
        targets: list[SourceConfig] = []
        if source_ids:
            for sid in source_ids:
                if cfg := reg.get(sid):
                    targets.append(cfg)
        else:
            targets = reg.enabled_sources()

        result = GovtIngestResult()
        if not targets:
            return result

        with session_scope() as s:
            profile = GovtRepository(s).get_profile()

        sem = asyncio.Semaphore(concurrency)

        async def _scrape_one(cfg: SourceConfig) -> tuple[list[RawGovtNotice], SourceRunRecord]:
            async with sem:
                adapter = build_adapter(cfg)
                return await adapter.run()

        outcomes = await asyncio.gather(*(_scrape_one(cfg) for cfg in targets))

        for raw_notices, run_rec in outcomes:
            result.total_found += run_rec.vacancies_found
            vacancies: list[GovtVacancy] = []

            if run_rec.status == SourceFetchStatus.OK and raw_notices:
                pdf_budget = self.max_pdfs_per_source
                for n in raw_notices:
                    pdf_fields: dict = {}
                    is_scanned = False
                    pdf_parsed = False
                    if self.enrich_pdfs and n.pdf_url and pdf_budget > 0:
                        with session_scope() as s:
                            cached = GovtRepository(s).get_pdf_cache(n.pdf_url)
                        if cached is not None:
                            pdf_fields = cached["extracted"]
                            is_scanned = cached["is_scanned"]
                            pdf_parsed = bool(cached["text_excerpt"])
                        else:
                            pdf_budget -= 1
                            excerpt, pdf_fields, is_scanned, sha = await fetch_and_parse_pdf(n.pdf_url)
                            pdf_parsed = bool(excerpt)
                            if sha:
                                with session_scope() as s:
                                    GovtRepository(s).save_pdf_cache(
                                        n.pdf_url, sha, excerpt, pdf_fields, is_scanned
                                    )
                    v = _merge_fields(n, pdf_fields, is_scanned, pdf_parsed)
                    evaluate_vacancy(v, profile)
                    vacancies.append(v)

            with session_scope() as s:
                repo = GovtRepository(s)
                if vacancies:
                    new_c, upd_c = repo.sync_source_vacancies(run_rec.source_id, vacancies)
                    run_rec.vacancies_new = new_c
                    run_rec.vacancies_updated = upd_c
                    result.total_new += new_c
                    result.total_updated += upd_c
                repo.record_source_run(run_rec)
            result.runs.append(run_rec)

        return result


def reevaluate_all_vacancies() -> int:
    """Re-evaluate eligibility & relevance for all stored vacancies after profile edits."""
    with session_scope() as s:
        repo = GovtRepository(s)
        profile = repo.get_profile()
        vacancies = repo.all_vacancies()
        for v in vacancies:
            evaluate_vacancy(v, profile)
        repo.update_evaluations(vacancies)
        return len(vacancies)
