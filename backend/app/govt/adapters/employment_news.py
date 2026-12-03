"""Employment News (Publications Division) scraper adapter."""
from __future__ import annotations

from typing import Iterable

from app.govt.adapters.base import GovtAdapter
from app.govt.domain.entities import RawGovtNotice


class EmploymentNewsAdapter(GovtAdapter):
    source_id = "employment_news"

    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        html, _ = await self.fetch_text(self.config.recruitment_url)
        return self.extract_notice_links(html, self.config.recruitment_url)
