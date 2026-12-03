"""DRDO & RAC (Defence Research & Development Organisation) scraper adapter."""
from __future__ import annotations

from typing import Iterable

from app.govt.adapters.base import GovtAdapter
from app.govt.domain.entities import RawGovtNotice


class DRDOAdapter(GovtAdapter):
    source_id = "drdo"

    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        all_notices: list[RawGovtNotice] = []
        seen: set[str] = set()
        for url in (self.config.recruitment_url, "https://rac.gov.in/index.php?lang=en&id=0"):
            try:
                html, _ = await self.fetch_text(url)
            except Exception:
                if not all_notices and url.endswith("id=0"):
                    raise
                continue
            for n in self.extract_notice_links(html, url):
                if n.external_id not in seen:
                    seen.add(n.external_id)
                    n.is_technical = True
                    n.department = "Ministry of Defence (R&D)"
                    all_notices.append(n)
        return all_notices
