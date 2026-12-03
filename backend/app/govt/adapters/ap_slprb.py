"""AP Police Recruitment Board (AP SLPRB) scraper adapter."""
from __future__ import annotations

from typing import Iterable

from app.govt.adapters.base import GovtAdapter
from app.govt.domain.entities import RawGovtNotice
from app.govt.domain.enums import GovtSector


class APSLPRBAdapter(GovtAdapter):
    source_id = "ap_slprb"

    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        html, _ = await self.fetch_text(self.config.recruitment_url)
        notices = self.extract_notice_links(html, self.config.recruitment_url)
        for n in notices:
            n.sector = GovtSector.POLICE
            n.location = "Andhra Pradesh"
        return notices
