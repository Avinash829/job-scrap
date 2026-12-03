"""Government Jobs Intelligence Portal API routes."""
from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.govt.core.registry import get_govt_registry
from app.govt.db.repository import GovtRepository, GovtVacancyFilter
from app.govt.domain.entities import (
    GovtVacancy,
    UserEligibilityProfile,
    VacancyTrackingState,
)
from app.govt.pipeline.export import export_govt_snapshot
from app.govt.pipeline.orchestrator import GovtIngestPipeline, reevaluate_all_vacancies

log = logging.getLogger(__name__)

router = APIRouter(prefix="/govt", tags=["govt"])

_SCRAPE_STATE: dict = {"running": False, "last_result": None, "error": None}


def get_govt_repo(session: Session = Depends(get_session)) -> GovtRepository:
    return GovtRepository(session)


class GovtJobPage(BaseModel):
    items: list[GovtVacancy]
    total: int
    limit: int
    offset: int


class TrackingPatch(BaseModel):
    saved: bool | None = None
    interested: bool | None = None
    not_interested: bool | None = None
    applied: bool | None = None
    not_eligible: bool | None = None
    notes: str | None = None


@router.get("/jobs", response_model=GovtJobPage)
def list_govt_jobs(
    repo: GovtRepository = Depends(get_govt_repo),
    category: list[str] | None = Query(default=None),
    sector: list[str] | None = Query(default=None),
    education: list[str] | None = Query(default=None),
    eligibility: list[str] | None = Query(default=None),
    application_status: list[str] | None = Query(default=None),
    location: str | None = None,
    organization: str | None = None,
    branch: str | None = None,
    recruitment_type: str | None = None,
    salary_min: int | None = Query(default=None, ge=0),
    max_age_limit: int | None = Query(default=None, ge=14, le=70),
    max_experience_years: float | None = Query(default=None, ge=0),
    closing_within_days: int | None = Query(default=None, ge=1, le=365),
    technical_only: bool | None = None,
    q: str | None = None,
    saved_only: bool = False,
    hide_not_interested: bool = False,
    order_by: str = Query(
        default="relevance",
        pattern="^(recently_discovered|recently_posted|deadline|salary|relevance)$",
    ),
    limit: int = Query(default=40, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> GovtJobPage:
    items, total = repo.search(
        GovtVacancyFilter(
            categories=category,
            sectors=sector,
            education=education,
            eligibility=eligibility,
            application_status=application_status,
            location=location,
            organization=organization,
            branch=branch,
            recruitment_type=recruitment_type,
            salary_min=salary_min,
            max_age_limit=max_age_limit,
            max_experience_years=max_experience_years,
            closing_within_days=closing_within_days,
            technical_only=technical_only,
            query=q,
            saved_only=saved_only,
            hide_not_interested=hide_not_interested,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
    )
    return GovtJobPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/stats")
def govt_stats(repo: GovtRepository = Depends(get_govt_repo)) -> dict:
    return repo.stats()


@router.get("/sources")
def govt_sources(repo: GovtRepository = Depends(get_govt_repo)) -> dict:
    reg = get_govt_registry()
    latest = repo.latest_source_runs()
    history = repo.source_run_history(limit=50)
    sources = []
    for cfg in reg.all_sources():
        run = latest.get(cfg.id)
        sources.append(
            {
                "id": cfg.id,
                "name": cfg.name,
                "group": cfg.group,
                "url": cfg.url,
                "recruitment_url": cfg.recruitment_url,
                "category": cfg.category.value,
                "default_sector": cfg.default_sector.value,
                "enabled": cfg.enabled,
                "interval_hours": cfg.interval_hours,
                "fetch_mode": cfg.fetch_mode,
                "last_status": run.status.value if run else "never",
                "last_run_at": run.started_at.isoformat() if run else None,
                "vacancies_found": run.vacancies_found if run else 0,
                "error_message": run.error_message if run else None,
            }
        )
    return {
        "schedule": reg.schedule,
        "sources": sources,
        "history": [h.model_dump(mode="json") for h in history],
    }


async def _run_scrape_bg(source_ids: list[str] | None) -> None:
    _SCRAPE_STATE["running"] = True
    _SCRAPE_STATE["error"] = None
    try:
        res = await GovtIngestPipeline(enrich_pdfs=True).run_sources(source_ids)
        _SCRAPE_STATE["last_result"] = {
            "total_found": res.total_found,
            "total_new": res.total_new,
            "total_updated": res.total_updated,
            "sources_checked": len(res.runs),
        }
        try:
            export_govt_snapshot("../frontend/public/govt_jobs.json")
        except Exception as exc:
            log.debug("govt snapshot export skipped in bg: %s", exc)
    except Exception as exc:  # noqa: BLE001
        _SCRAPE_STATE["error"] = str(exc)
    finally:
        _SCRAPE_STATE["running"] = False


@router.post("/scrape")
async def trigger_govt_scrape(
    background_tasks: BackgroundTasks,
    source_id: str | None = Query(default=None),
) -> dict:
    if _SCRAPE_STATE["running"]:
        return {"started": False, "message": "Scrape already running", "state": _SCRAPE_STATE}
    if source_id and get_govt_registry().get(source_id) is None:
        raise HTTPException(status_code=404, detail=f"Unknown govt source '{source_id}'")

    background_tasks.add_task(_run_scrape_bg, [source_id] if source_id else None)
    return {
        "started": True,
        "target": source_id or "all_enabled",
    }


@router.get("/scrape/status")
def scrape_status() -> dict:
    return dict(_SCRAPE_STATE)


@router.get("/profile", response_model=UserEligibilityProfile)
def get_govt_profile(repo: GovtRepository = Depends(get_govt_repo)) -> UserEligibilityProfile:
    return repo.get_profile()


@router.put("/profile", response_model=UserEligibilityProfile)
def update_govt_profile(
    profile: UserEligibilityProfile,
    session: Session = Depends(get_session),
) -> UserEligibilityProfile:
    repo = GovtRepository(session)
    saved = repo.save_profile(profile)
    session.commit()
    reevaluate_all_vacancies()
    return saved


@router.get("/tracking")
def get_tracking(repo: GovtRepository = Depends(get_govt_repo)) -> dict[str, VacancyTrackingState]:
    return repo.get_tracking_map()


@router.put("/tracking/{vacancy_key:path}", response_model=VacancyTrackingState)
def update_tracking(
    vacancy_key: str,
    patch: TrackingPatch,
    session: Session = Depends(get_session),
) -> VacancyTrackingState:
    repo = GovtRepository(session)
    current = repo.get_tracking_map().get(vacancy_key) or VacancyTrackingState(vacancy_key=vacancy_key)
    for field in ("saved", "interested", "not_interested", "applied", "not_eligible", "notes"):
        val = getattr(patch, field)
        if val is not None:
            setattr(current, field, val)
    saved = repo.upsert_tracking(current)
    session.commit()
    return saved


@router.get("/jobs/{vacancy_key:path}", response_model=GovtVacancy)
def get_govt_job_detail(
    vacancy_key: str,
    repo: GovtRepository = Depends(get_govt_repo),
) -> GovtVacancy:
    v = repo.get_by_key(vacancy_key)
    if v is None:
        raise HTTPException(status_code=404, detail="govt vacancy not found")
    return v
