"""Static JSON snapshot export for Government Jobs panel (instant Vercel CDN loading)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.db.session import session_scope
from app.govt.core.registry import get_govt_registry
from app.govt.db.repository import GovtRepository, GovtVacancyFilter
from app.govt.eligibility.evaluator import compute_application_status


def export_govt_snapshot(out_path: str) -> dict:
    """Export active govt vacancies, stats, source health, and profile snapshot."""
    now = datetime.now(timezone.utc)
    reg = get_govt_registry()

    with session_scope() as s:
        repo = GovtRepository(s)
        vacancies, _ = repo.search(GovtVacancyFilter(limit=5000, offset=0))
        stats = repo.stats()
        latest_runs = repo.latest_source_runs()
        profile = repo.get_profile()

    sources_out = []
    for cfg in reg.all_sources():
        run = latest_runs.get(cfg.id)
        sources_out.append(
            {
                "id": cfg.id,
                "name": cfg.name,
                "group": cfg.group,
                "url": cfg.url,
                "recruitment_url": cfg.recruitment_url,
                "category": cfg.category.value,
                "default_sector": cfg.default_sector.value,
                "enabled": cfg.enabled,
                "fetch_mode": cfg.fetch_mode,
                "last_status": run.status.value if run else "never",
                "last_run_at": run.started_at.isoformat() if run else None,
                "vacancies_found": run.vacancies_found if run else 0,
                "error_message": run.error_message if run else None,
            }
        )

    items_out = []
    for v in vacancies:
        v.application_status = compute_application_status(v.opening_date, v.closing_date, now)
        items_out.append(v.model_dump(mode="json"))

    payload = {
        "generated_at": now.isoformat(timespec="seconds"),
        "stats": stats,
        "profile": profile.model_dump(mode="json"),
        "sources": sources_out,
        "vacancies": items_out,
    }

    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    path.write_text(text, encoding="utf-8")
    return {
        "path": str(path),
        "vacancies": len(items_out),
        "sources": len(sources_out),
        "kb": round(len(text.encode("utf-8")) / 1024, 1),
    }
