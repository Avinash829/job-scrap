"""SEBI Careers (Securities and Exchange Board of India) scraper adapter."""
from __future__ import annotations

from typing import Iterable

from app.govt.adapters.base import GovtAdapter
from app.govt.domain.entities import RawGovtNotice


class SEBIAdapter(GovtAdapter):
    source_id = "sebi"

    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        html, _ = await self.fetch_text(self.config.recruitment_url)
        return self.extract_notice_links(html, self.config.recruitment_url)
