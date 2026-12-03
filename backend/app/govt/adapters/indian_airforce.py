"""Indian Air Force (careerairforce.gov.in) scraper adapter."""
from __future__ import annotations

from typing import Iterable

from app.govt.adapters.base import GovtAdapter
from app.govt.domain.entities import RawGovtNotice
from app.govt.domain.enums import GovtSector


class IndianAirForceAdapter(GovtAdapter):
    source_id = "indian_airforce"

    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        html, _ = await self.fetch_text(self.config.recruitment_url)
        notices = self.extract_notice_links(html, self.config.recruitment_url)
        for n in notices:
            n.sector = GovtSector.DEFENCE
        return notices
