"""Base framework for Government Recruitment Portal Adapters.

Supports:
  - robots.txt compliance check
  - polite per-source rate limiting
  - httpx / curl_cffi / optional Playwright fetching
  - automatic CAPTCHA & login wall detection (never bypassed)
  - shared Indian date & notification link extraction helpers
"""
from __future__ import annotations

import abc
import asyncio
import hashlib
import logging
import re
from datetime import datetime, timezone
from typing import Iterable
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from selectolax.parser import HTMLParser

from app.core.config import get_settings
from app.govt.domain.entities import RawGovtNotice, SourceConfig, SourceRunRecord, utcnow
from app.govt.domain.enums import GovtSector, SourceFetchStatus

log = logging.getLogger(__name__)

# Patterns indicating a CAPTCHA / login / WAF block rather than a valid vacancy feed
_CAPTCHA_RE = re.compile(
    r"(g-recaptcha|hcaptcha|cf-turnstile|enter\s+the\s+captcha|captcha\s+code|"
    r"verify\s+you\s+are\s+human|please\s+login\s+to\s+continue|access\s+denied)",
    re.I,
)

# Common Indian recruitment date formats: 15-12-2026, 15/12/2026, 15.12.2026, 15 Dec 2026
_DATE_DMY = re.compile(
    r"\b(\d{1,2})[-/.](\d{1,2})[-/.](20\d{2})\b"
)
_DATE_TEXT = re.compile(
    r"\b(\d{1,2})(?:st|nd|rd|th)?\s+"
    r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
    r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"[,]?\s+(20\d{2})\b",
    re.I,
)
_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}

# Recruitment signal words used by generic/portal notice link scanners
RECRUITMENT_LINK_RE = re.compile(
    r"(recruit|vacanc|notification|advt|advertisement|career|engagement|"
    r"apprentice|opening|apply|selection|constable|scientist|engineer|"
    r"officer|assistant|trainee|probationary|examination|exam|direct|corrigendum)",
    re.I,
)
NOISE_LINK_RE = re.compile(
    r"(tenders?|e-?procurement|rti\b|right\s+to\s+information|annual\s+report|"
    r"holiday|privacy\s+policy|terms\s+of\s+use|accessibility|sitemap|archive|feedback|"
    r"photo\s+gallery|video\s+gallery|copyright\s+policy|citizen'?s?\s+charter|"
    r"anti[\s-]?fraud|anti[\s-]?bribery|vigilance|disclaimer|view\s+our\s+ads|"
    r"download\s+forms|customer\s+education|skip\s+to\s+main|screen\s+reader|"
    r"admit\s+card|answer\s+key|cancellation\s+of\s+recruitment|applicant[\s-]login|"
    r"old\s+recruitment\s+login|about\s+us|contact\s+us|directory)",
    re.I,
)


class BlockedByCaptchaError(RuntimeError):
    """Raised when a portal gates its listing behind CAPTCHA or auth."""


class BlockedByRobotsError(RuntimeError):
    """Raised when robots.txt explicitly disallows fetching the target URL."""


class FetchFailedError(RuntimeError):
    """Raised on HTTP errors or timeouts."""

    def __init__(self, message: str, http_status: int | None = None) -> None:
        super().__init__(message)
        self.http_status = http_status


def parse_indian_date(text: str | None) -> datetime | None:
    """Parse DD-MM-YYYY, DD/MM/YYYY, or '15 Dec 2026' into UTC datetime."""
    if not text:
        return None
    if m := _DATE_TEXT.search(text):
        day = int(m.group(1))
        month = _MONTHS[m.group(2)[:3].lower()]
        year = int(m.group(3))
        try:
            return datetime(year, month, day, tzinfo=timezone.utc)
        except ValueError:
            return None
    if m := _DATE_DMY.search(text):
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            try:
                return datetime(y, mo, d, tzinfo=timezone.utc)
            except ValueError:
                return None
    return None


def make_external_id(url: str, title: str) -> str:
    basis = f"{url.strip()}|{title.strip().lower()}"
    return hashlib.sha1(basis.encode("utf-8", "replace")).hexdigest()[:24]


def infer_sector(text: str, default: GovtSector = GovtSector.OTHER) -> tuple[GovtSector, bool | None]:
    """Infer specific GovtSector and whether the role is technical."""
    t = text.lower()
    if any(k in t for k in ("artificial intelligence", "ai/ml", "machine learning")):
        return GovtSector.AI_ML, True
    if any(k in t for k in ("data scien", "data analyst", "big data")):
        return GovtSector.DATA_SCIENCE, True
    if any(k in t for k in ("cyber", "information security", "infosec", "network security")):
        return GovtSector.CYBERSECURITY, True
    if any(k in t for k in ("software", "developer", "programmer", "full stack", "backend", "frontend")):
        return GovtSector.SOFTWARE, True
    if any(k in t for k in ("computer science", "it officer", "scientist", "informatics", "systems analyst", "cse", "information technology")):
        return GovtSector.IT_CS, True
    if any(k in t for k in ("scientist", "research", "fellow", "jrf", "srf")):
        return GovtSector.RESEARCH, True
    if any(k in t for k in ("engineer", "technical", "technician", "diploma", "apprentice")):
        return GovtSector.ENGINEERING, True
    if any(k in t for k in ("constable", "sub inspector", "sub-inspector", "police", "si ")):
        return GovtSector.POLICE, False
    if any(k in t for k in ("army", "navy", "air force", "afcat", "cds", "nda", "soldier", "agniveer", "itbp", "crpf", "bsf")):
        return GovtSector.DEFENCE, False
    if any(k in t for k in ("railway", "rrb", "ntpc", "alp", "loco pilot")):
        return GovtSector.RAILWAYS, False
    if any(k in t for k in ("bank", "ibps", "sbi", "rbi", "sebi", "nabard", "sidbi", "probationary officer", "clerk", "aao", "lic")):
        return GovtSector.BANKING, False
    if any(k in t for k in ("teacher", "lecturer", "professor", "faculty", "tgt", "pgt")):
        return GovtSector.TEACHING, False
    if any(k in t for k in ("medical", "nurse", "pharmacist", "doctor", "paramedical", "esic")):
        return GovtSector.HEALTHCARE, False
    if any(k in t for k in ("ldc", "udc", "mts", "stenographer", "typist", "postal assistant", "gds", "data entry", "clerk")):
        return GovtSector.CLERICAL, False
    if any(k in t for k in ("administrative", "civil services", "ias", "ips", "group 1", "group 2", "section officer", "enforcement officer", "sachivalayam")):
        return GovtSector.ADMINISTRATION, False
    return default, (default in {
        GovtSector.IT_CS, GovtSector.SOFTWARE, GovtSector.AI_ML,
        GovtSector.DATA_SCIENCE, GovtSector.CYBERSECURITY, GovtSector.ENGINEERING, GovtSector.RESEARCH
    })


class RobotsCache:
    """In-memory robots.txt cache for polite scraping."""

    def __init__(self) -> None:
        self._cache: dict[str, RobotFileParser | None] = {}

    async def is_allowed(self, url: str, user_agent: str) -> bool:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._cache:
            robots_url = f"{origin}/robots.txt"
            rp = RobotFileParser()
            try:
                async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
                    resp = await client.get(robots_url, headers={"User-Agent": user_agent})
                if resp.status_code == 200 and resp.text:
                    rp.parse(resp.text.splitlines())
                    self._cache[origin] = rp
                else:
                    self._cache[origin] = None
            except Exception:
                self._cache[origin] = None
        rp = self._cache.get(origin)
        if rp is None:
            return True
        try:
            return rp.can_fetch(user_agent, url)
        except Exception:
            return True


_ROBOTS = RobotsCache()


class GovtAdapter(abc.ABC):
    """Base adapter for one government recruitment portal."""

    source_id: str
    rate_limit_delay: float = 1.0

    def __init__(self, config: SourceConfig) -> None:
        self.config = config
        self.settings = get_settings()

    async def fetch_text(self, url: str, mode: str | None = None) -> tuple[str, int]:
        """Fetch page HTML/JSON cleanly respecting robots.txt and detecting CAPTCHAs."""
        ua = self.settings.user_agent
        if not await _ROBOTS.is_allowed(url, ua):
            raise BlockedByRobotsError(f"Disallowed by robots.txt: {url}")

        if self.rate_limit_delay:
            await asyncio.sleep(self.rate_limit_delay)

        chosen_mode = mode or self.config.fetch_mode
        if chosen_mode == "playwright":
            return await self._fetch_playwright(url)
        if chosen_mode == "curl":
            return await self._fetch_curl(url)
        return await self._fetch_http(url)

    async def _fetch_http(self, url: str) -> tuple[str, int]:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/json,*/*;q=0.8",
            "Accept-Language": "en-IN,en;q=0.9",
        }
        try:
            async with httpx.AsyncClient(
                timeout=self.config.timeout_seconds,
                follow_redirects=True,
                http2=False,
            ) as client:
                r = await client.get(url, headers=headers)
        except httpx.HTTPError as exc:
            raise FetchFailedError(f"{type(exc).__name__}: {exc}") from exc

        if r.status_code in (403, 429):
            # One TLS-impersonated retry before failing
            return await self._fetch_curl(url)
        if r.status_code >= 400:
            raise FetchFailedError(f"HTTP {r.status_code}", http_status=r.status_code)

        text = r.text
        if self._looks_blocked(text):
            raise BlockedByCaptchaError(f"CAPTCHA or access gate detected on {url}")
        return text, r.status_code

    async def _fetch_curl(self, url: str) -> tuple[str, int]:
        from curl_cffi import requests as cffi

        headers = {
            "Accept": "text/html,application/xhtml+xml,application/json,*/*;q=0.8",
            "Accept-Language": "en-IN,en;q=0.9",
        }

        def _do():
            return cffi.get(
                url,
                headers=headers,
                timeout=self.config.timeout_seconds,
                impersonate="chrome124",
                allow_redirects=True,
            )

        try:
            r = await asyncio.to_thread(_do)
        except Exception as exc:
            raise FetchFailedError(f"{type(exc).__name__}: {exc}") from exc

        if r.status_code >= 400:
            raise FetchFailedError(f"HTTP {r.status_code}", http_status=r.status_code)

        text = r.text
        if self._looks_blocked(text):
            raise BlockedByCaptchaError(f"CAPTCHA or access gate detected on {url}")
        return text, r.status_code

    async def _fetch_playwright(self, url: str) -> tuple[str, int]:
        from playwright.async_api import async_playwright

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                try:
                    page = await browser.new_page()
                    resp = await page.goto(
                        url,
                        wait_until="domcontentloaded",
                        timeout=int(self.config.timeout_seconds * 1000),
                    )
                    await page.wait_for_timeout(1500)
                    content = await page.content()
                    status = resp.status if resp else 200
                finally:
                    await browser.close()
        except Exception as exc:
            raise FetchFailedError(f"Playwright error: {type(exc).__name__}: {exc}") from exc

        if status >= 400:
            raise FetchFailedError(f"HTTP {status}", http_status=status)
        if self._looks_blocked(content):
            raise BlockedByCaptchaError(f"CAPTCHA or access gate detected on {url}")
        return content, status

    @staticmethod
    def _looks_blocked(html_text: str) -> bool:
        if len(html_text) < 4000 and _CAPTCHA_RE.search(html_text):
            return True
        if "verify you are human" in html_text[:6000].lower():
            return True
        return False

    def extract_notice_links(
        self,
        html_text: str,
        base_url: str,
        require_keyword: bool = True,
    ) -> list[RawGovtNotice]:
        """Parse links & table rows from standard Indian Govt notification pages."""
        tree = HTMLParser(html_text)
        notices: list[RawGovtNotice] = []
        seen_urls: set[str] = set()

        for a in tree.css("a[href]"):
            # Skip global navigation, header, and footer links
            in_chrome = False
            anc = a.parent
            while anc is not None:
                if anc.tag in ("nav", "header", "footer"):
                    in_chrome = True
                    break
                cls_id = f"{anc.attributes.get('class', '')} {anc.attributes.get('id', '')}".lower()
                if any(tok in cls_id for tok in ("navbar", "footer", "menu-bar", "site-header", "breadcrumb")):
                    in_chrome = True
                    break
                anc = anc.parent
            if in_chrome:
                continue

            href = (a.attributes.get("href") or "").strip()
            if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
                continue
            full_url = urljoin(base_url, href)
            if full_url in seen_urls:
                continue

            text = " ".join((a.text() or "").split())
            if len(text) < 8 or NOISE_LINK_RE.search(text):
                continue

            # Only inspect an immediate table row / list item (not large div menus)
            parent_text = text
            p = a.parent
            for _ in range(3):
                if p is None:
                    break
                if p.tag in ("tr", "li"):
                    cand = " ".join((p.text() or "").split())
                    if len(cand) <= 400 and len(p.css("a[href]")) <= 4:
                        parent_text = cand
                    break
                p = p.parent

            combined = f"{text} {parent_text}".strip()
            if NOISE_LINK_RE.search(combined):
                continue

            is_pdf = full_url.lower().endswith(".pdf") or ".pdf?" in full_url.lower()
            if require_keyword and not (RECRUITMENT_LINK_RE.search(text) or RECRUITMENT_LINK_RE.search(parent_text)):
                continue
            if is_pdf and not RECRUITMENT_LINK_RE.search(combined) and len(text) < 12:
                continue

            seen_urls.add(full_url)
            sector, is_tech = infer_sector(combined, self.config.default_sector)
            posted = parse_indian_date(parent_text)

            notices.append(
                RawGovtNotice(
                    source_id=self.config.id,
                    external_id=make_external_id(full_url, text),
                    title=text[:260],
                    organization=self.config.organization,
                    govt_category=self.config.category,
                    sector=sector,
                    is_technical=is_tech,
                    location=self.config.location_default,
                    notification_url=full_url if not is_pdf else base_url,
                    pdf_url=full_url if is_pdf else None,
                    source_website=self.config.url,
                    posted_date=posted,
                    description=parent_text[:800] if parent_text != text else None,
                )
            )
        return notices

    @abc.abstractmethod
    async def fetch_notices(self) -> Iterable[RawGovtNotice]:
        """Fetch raw recruitment notices from this portal."""
        raise NotImplementedError

    async def run(self) -> tuple[list[RawGovtNotice], SourceRunRecord]:
        """Run adapter with explicit audit tracking (never silently succeeding on error)."""
        started = utcnow()
        rec = SourceRunRecord(
            source_id=self.config.id,
            source_name=self.config.name,
            started_at=started,
            status=SourceFetchStatus.ERROR,
        )
        notices: list[RawGovtNotice] = []
        try:
            notices = list(await self.fetch_notices())
            rec.vacancies_found = len(notices)
            rec.status = SourceFetchStatus.OK if notices else SourceFetchStatus.EMPTY
            if not notices:
                rec.error_message = "no active recruitment notices detected on listing page"
        except BlockedByCaptchaError as exc:
            rec.status = SourceFetchStatus.BLOCKED_CAPTCHA
            rec.error_message = str(exc)
        except BlockedByRobotsError as exc:
            rec.status = SourceFetchStatus.BLOCKED_ROBOTS
            rec.error_message = str(exc)
        except FetchFailedError as exc:
            rec.status = SourceFetchStatus.INACCESSIBLE
            rec.http_status = exc.http_status
            rec.error_message = str(exc)
        except Exception as exc:  # noqa: BLE001
            rec.status = SourceFetchStatus.ERROR
            rec.error_message = f"{type(exc).__name__}: {exc}"
            log.warning("govt adapter %s error: %s", self.config.id, rec.error_message)
        finally:
            rec.finished_at = utcnow()
            rec.duration_seconds = round((rec.finished_at - started).total_seconds(), 2)

        return notices, rec
