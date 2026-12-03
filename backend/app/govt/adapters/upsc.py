"""Union Public Service Commission (UPSC) scraper adapter."""
from __future__ import annotations

from typing import Iterable

from app.govt.adapters.base import GovtAdapter
from app.govt.domain.entities import RawGovtNotice


class UPSCAdapter(GovtAdapter):
    source_id = "upsc"

    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        all_notices: list[RawGovtNotice] = []
        seen: set[str] = set()
        for target in (self.config.recruitment_url, self.config.url):
            try:
                html, _ = await self.fetch_text(target)
            except Exception:
                if target == self.config.url:
                    raise
                continue
            for n in self.extract_notice_links(html, target):
                if n.external_id not in seen:
                    seen.add(n.external_id)
                    n.department = "Central Civil & Engineering Services"
                    all_notices.append(n)
        return all_notices
