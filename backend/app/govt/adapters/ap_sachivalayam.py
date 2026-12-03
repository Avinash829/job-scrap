"""AP Grama/Ward Sachivalayam (GSWS / VSWS) scraper adapter."""
from __future__ import annotations

from typing import Iterable

from app.govt.adapters.base import GovtAdapter
from app.govt.domain.entities import RawGovtNotice


class APSachivalayamAdapter(GovtAdapter):
    source_id = "ap_sachivalayam"

    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        html, _ = await self.fetch_text(self.config.recruitment_url)
        notices = self.extract_notice_links(html, self.config.recruitment_url)
        for n in notices:
            n.department = "Grama / Ward Secretariats"
            n.location = "Andhra Pradesh"
        return notices
