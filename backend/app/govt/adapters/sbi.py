"""SBI Careers (State Bank of India) scraper adapter."""
from __future__ import annotations

from typing import Iterable

from app.govt.adapters.base import GovtAdapter
from app.govt.domain.entities import RawGovtNotice
from app.govt.domain.enums import GovtSector


class SBIAdapter(GovtAdapter):
    source_id = "sbi"

    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        html, _ = await self.fetch_text(self.config.recruitment_url)
        notices = self.extract_notice_links(html, self.config.recruitment_url)
        for n in notices:
            if any(k in n.title.lower() for k in ("specialist", "it ", "system", "cyber", "tech", "data")):
                n.is_technical = True
                n.sector = GovtSector.IT_CS
            else:
                n.sector = GovtSector.BANKING
        return notices
