"""FCI (Food Corporation of India) scraper adapter."""
from __future__ import annotations

from typing import Iterable

from app.govt.adapters.base import GovtAdapter
from app.govt.domain.entities import RawGovtNotice


class FCIAdapter(GovtAdapter):
    source_id = "fci"

    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        html, _ = await self.fetch_text(self.config.recruitment_url)
        notices = self.extract_notice_links(html, self.config.recruitment_url)
        for n in notices:
            n.department = "Ministry of Consumer Affairs & Food"
        return notices
