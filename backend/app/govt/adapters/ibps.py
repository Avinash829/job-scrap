"""IBPS (Institute of Banking Personnel Selection) scraper adapter."""
from __future__ import annotations

from typing import Iterable

from app.govt.adapters.base import GovtAdapter
from app.govt.domain.entities import RawGovtNotice
from app.govt.domain.enums import GovtSector


class IBPSAdapter(GovtAdapter):
    source_id = "ibps"

    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        html, _ = await self.fetch_text(self.config.recruitment_url)
        notices = self.extract_notice_links(html, self.config.recruitment_url)
        for n in notices:
            if "it officer" in n.title.lower() or "specialist" in n.title.lower():
                n.is_technical = True
                n.sector = GovtSector.IT_CS
            else:
                n.sector = GovtSector.BANKING
        return notices
