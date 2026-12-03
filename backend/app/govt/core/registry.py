"""Centralized configurable source registry for Government Jobs Portal."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

from app.core.config import BACKEND_ROOT
from app.govt.domain.entities import SourceConfig

SOURCES_PATH = BACKEND_ROOT / "govt_sources.yaml"


class GovtSourceRegistry:
    """Loads and queries govt_sources.yaml."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or SOURCES_PATH
        raw = yaml.safe_load(self.path.read_text(encoding="utf-8")) or {}
        self.schedule: dict = raw.get("schedule", {"daily_time_ist": "07:00", "cron_utc": "30 1 * * *"})
        self._sources: list[SourceConfig] = [
            SourceConfig(**entry) for entry in (raw.get("sources") or [])
        ]
        self._by_id: dict[str, SourceConfig] = {s.id: s for s in self._sources}

    def all_sources(self) -> list[SourceConfig]:
        return list(self._sources)

    def enabled_sources(self) -> list[SourceConfig]:
        return [s for s in self._sources if s.enabled]

    def get(self, source_id: str) -> SourceConfig | None:
        return self._by_id.get(source_id)


@lru_cache(maxsize=1)
def get_govt_registry() -> GovtSourceRegistry:
    return GovtSourceRegistry()
