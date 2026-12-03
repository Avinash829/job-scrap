"""BARC (Bhabha Atomic Research Centre) scraper adapter."""
from __future__ import annotations

from typing import Iterable

from app.govt.adapters.base import GovtAdapter
from app.govt.domain.entities import RawGovtNotice


class BARCAdapter(GovtAdapter):
    source_id = "barc"

    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        html, _ = await self.fetch_text(self.config.recruitment_url)
        notices = self.extract_notice_links(html, self.config.recruitment_url)
        for n in notices:
            n.is_technical = True
            n.department = "Department of Atomic Energy"
        return notices
