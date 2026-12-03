"""Official Government Notification PDF Downloader & Structured Field Extractor.

Extracts factual metadata from downloaded PDF bytes using PyMuPDF (`fitz`).
If a PDF is image-based / scanned (no selectable text), flags `is_scanned=True`
and leaves missing fields as None—never hallucinating values.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import re
from datetime import datetime, timezone

import pymupdf
import httpx

from app.govt.adapters.base import parse_indian_date
from app.govt.domain.enums import QualificationLevel

log = logging.getLogger(__name__)

MAX_PDF_BYTES = 15 * 1024 * 1024  # 15 MB safety cap
MAX_PDF_PAGES = 20

_NOTIF_NO = re.compile(
    r"(?:advt\.?\s*no\.?|advertisement\s*no\.?|notification\s*no\.?|cen\s*no\.?|rectt\.?\s*no\.?)"
    r"\s*[:\-]?\s*([A-Z0-9][A-Z0-9/\-_.() ]{3,45})",
    re.I,
)
_VACANCIES = re.compile(
    r"(?:total\s+(?:no\.?\s*of\s+)?vacancies|total\s+posts|number\s+of\s+posts|vacancies\s*[:\-])\s*[:\-]?\s*(\d{1,6})",
    re.I,
)
_AGE_RANGE = re.compile(
    r"(?:age\s*limit|age\s*criteria)\s*[:\-]?\s*(\d{2})\s*(?:to|-|–)\s*(\d{2})\s*years",
    re.I,
)
_MAX_AGE = re.compile(
    r"(?:maximum\s+age(?:\s+limit)?|upper\s+age(?:\s+limit)?|not\s+exceeding|max\.?\s*age(?:\s+limit)?)\s*[:\-]?\s*(\d{2})\s*years",
    re.I,
)
_MIN_AGE = re.compile(
    r"(?:minimum\s+age(?:\s+limit)?|lower\s+age(?:\s+limit)?|min\.?\s*age(?:\s+limit)?)\s*[:\-]?\s*(\d{2})\s*years",
    re.I,
)
_AGE_RELAX = re.compile(
    r"(age\s+relaxation[^\n.]{0,180}(?:\n[^\n.]{0,120})?)",
    re.I,
)
_PAY_LEVEL = re.compile(
    r"(?:pay\s*level\s*[-–:]?\s*\d{1,2}[A-Z]?(?:\s*\([^)]+\))?"
    r"|(?:rs\.?|₹|inr)\s*[\d,]+\s*(?:-|–|to)\s*(?:rs\.?|₹|inr)?\s*[\d,]+"
    r"|stipend\s*[:\-]?\s*(?:rs\.?|₹|inr)\s*[\d,]+(?:\s*/\s*(?:month|p\.?m\.?))?)",
    re.I,
)
_SALARY_NUM = re.compile(r"([\d,]{5,9})")
_FEE = re.compile(
    r"(?:application\s+fee|examination\s+fee|fee\s+payable)\s*[:\-]?\s*([^\n]{5,140})",
    re.I,
)
_SELECTION = re.compile(
    r"(?:selection\s+(?:process|procedure|methodology)|mode\s+of\s+selection)\s*[:\-]?\s*([^\n]{8,220})",
    re.I,
)
_OPENING_DATE = re.compile(
    r"(?:opening\s+date|commencement\s+of\s+online\s+application|start\s+date|apply\s+from)\s*[:\-]?\s*([^\n]{6,60})",
    re.I,
)
_CLOSING_DATE = re.compile(
    r"(?:closing\s+date|last\s+date(?:\s+for\s+(?:submission|receipt|applying|online\s+application))?|apply\s+(?:till|before|upto))\s*[:\-]?\s*([^\n]{6,60})",
    re.I,
)
_QUAL_CUTOFF = re.compile(
    r"(?:essential\s+qualification\s+as\s+on|crucial\s+date(?:\s+for\s+(?:eligibility|qualification))?|"
    r"must\s+possess[^\n]{0,40}on\s+or\s+before|"
    r"submit\s+(?:the\s+|their\s+)?degree(?:\s*/\s*provisional\s+degree)?\s+certificate\s+on\s+or\s+before|"
    r"provisional\s+degree\s+certificate\s+on\s+or\s+before)\s*[:\-]?\s*([^\n]{6,60})",
    re.I,
)
_FINAL_YEAR_OK = re.compile(
    r"\b(final\s+year\s+(?:students?|candidates?)\s+(?:are\s+)?(?:eligible|can\s+apply|may\s+apply)|"
    r"(?:appearing|appeared)\s+(?:in|for)\s+(?:their\s+|the\s+)?final\s+(?:year|semester)|"
    r"final\s+year\s+appearing|awaiting\s+(?:final\s+)?results?)\b",
    re.I,
)
_FINAL_YEAR_NO = re.compile(
    r"\b(final\s+year\s+students?\s+(?:are\s+)?not\s+eligible|"
    r"candidates?\s+(?:awaiting|appearing)\s+results?\s+(?:need\s+not|are\s+not\s+eligible))\b",
    re.I,
)
_EXP_YEARS = re.compile(
    r"(?:minimum\s+)?(\d{1,2})\s*\+?\s*years?\s+(?:of\s+)?(?:post[- ]qualification\s+)?experience",
    re.I,
)
_NO_EXP = re.compile(r"\b(freshers?\s+(?:can\s+apply|eligible)|no\s+(?:prior\s+)?experience\s+required)\b", re.I)

_DEGREE_KEYWORDS: list[tuple[re.Pattern[str], QualificationLevel, str]] = [
    (re.compile(r"\bm\.?\s*tech\b|\bm\.?\s*e\.?\b", re.I), QualificationLevel.MTECH, "M.Tech / M.E."),
    (re.compile(r"\bmca\b", re.I), QualificationLevel.MCA, "MCA"),
    (re.compile(r"\bb\.?\s*tech\b", re.I), QualificationLevel.BTECH, "B.Tech"),
    (re.compile(r"\bb\.?\s*e\.?\b|\b(?:graduate\s+engineers?|engineering\s+graduates?)\b", re.I), QualificationLevel.BE, "B.E. / B.Tech"),
    (re.compile(r"\bbca\b", re.I), QualificationLevel.BCA, "BCA"),
    (re.compile(r"\bb\.?\s*sc\b", re.I), QualificationLevel.BSC, "B.Sc"),
    (re.compile(r"\bany\s+graduat|\bgraduation\b|\bbachelor'?s\s+degree\b", re.I), QualificationLevel.ANY_GRADUATE, "Graduate"),
    (re.compile(r"\bdiploma\b", re.I), QualificationLevel.DIPLOMA, "Diploma"),
    (re.compile(r"\b12th\b|\b10\+2\b|\bintermediate\b|\bhsc\b|\bsenior\s+secondary\b", re.I), QualificationLevel.TWELFTH, "12th / Intermediate"),
    (re.compile(r"\b10th\b|\bmatriculation\b|\b10th\s+pass\b", re.I), QualificationLevel.TENTH, "10th / Matriculation"),
]

_DOB_MATRIC_NOISE = re.compile(
    r"(date\s+of\s+birth|dob|age\s+proof|testimonials|certificate|name\s+and\s+date|verification|declared)",
    re.I,
)
_DIPLOMA_CGPA_NOISE = re.compile(
    r"(degree\s*/\s*diploma|cgpa|ogpa|dgpa|conversion|percentage|equivalent)",
    re.I,
)

_BRANCH_NAME_RE = re.compile(
    r"\b(computer\s+science(?:\s*(?:&|and)\s*engineering)?|information\s+technology|"
    r"electronics\s*(?:&|and)\s*communication|artificial\s+intelligence|data\s+science)\b",
    re.I,
)
_BRANCH_ACRONYM_RE = re.compile(r"\b(CSE|IT|ECE|CS)\b")


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> tuple[str, bool]:
    """Extract text from PDF bytes using PyMuPDF. Returns (text, is_scanned)."""
    if not pdf_bytes:
        return "", True
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        chunks: list[str] = []
        for idx, page in enumerate(doc):
            if idx >= MAX_PDF_PAGES:
                break
            page_text = page.get_text("text") or ""
            if page_text.strip():
                chunks.append(page_text)
        full_text = "\n".join(chunks).strip()
        is_scanned = len(full_text) < 80
        return full_text, is_scanned
    finally:
        doc.close()


def parse_notification_fields(text: str) -> dict:
    """Parse structured vacancy fields from notification text without inventing missing fields."""
    if not text:
        return {}

    out: dict = {}

    if m := _NOTIF_NO.search(text):
        out["notification_number"] = " ".join(m.group(1).split())[:80]

    if m := _VACANCIES.search(text):
        try:
            out["vacancies_count"] = int(m.group(1))
        except ValueError:
            pass

    if m := _AGE_RANGE.search(text):
        out["min_age"] = int(m.group(1))
        out["max_age"] = int(m.group(2))
    else:
        if m := _MIN_AGE.search(text):
            out["min_age"] = int(m.group(1))
        if m := _MAX_AGE.search(text):
            out["max_age"] = int(m.group(1))

    if m := _AGE_RELAX.search(text):
        out["age_relaxation"] = " ".join(m.group(1).split())[:220]

    if m := _PAY_LEVEL.search(text):
        pay_str = " ".join(m.group(0).split())[:100]
        out["salary_pay_level"] = pay_str
        nums = [int(n.replace(",", "")) for n in _SALARY_NUM.findall(pay_str) if n.replace(",", "").isdigit()]
        if nums:
            out["salary_min"] = min(nums)
            if len(nums) > 1:
                out["salary_max"] = max(nums)

    if m := _FEE.search(text):
        out["application_fee"] = " ".join(m.group(1).split())[:150]

    if m := _SELECTION.search(text):
        out["selection_process"] = " ".join(m.group(1).split())[:220]

    if m := _OPENING_DATE.search(text):
        if dt := parse_indian_date(m.group(1)):
            out["opening_date"] = dt

    if m := _CLOSING_DATE.search(text):
        if dt := parse_indian_date(m.group(1)):
            out["closing_date"] = dt

    if m := _QUAL_CUTOFF.search(text):
        if dt := parse_indian_date(m.group(1)):
            out["qualification_cutoff_date"] = dt

    if _FINAL_YEAR_NO.search(text):
        out["final_year_eligible"] = False
    elif _FINAL_YEAR_OK.search(text):
        out["final_year_eligible"] = True

    if _NO_EXP.search(text):
        out["experience_required"] = "Fresher / No experience required"
        out["experience_min_years"] = 0.0
    elif m := _EXP_YEARS.search(text):
        yrs = float(m.group(1))
        out["experience_required"] = f"Minimum {int(yrs)} year(s) experience"
        out["experience_min_years"] = yrs

    quals: list[str] = []
    min_qual: QualificationLevel | None = None
    found_levels: list[QualificationLevel] = []

    def _valid_qual_match(level: QualificationLevel, m: re.Match[str]) -> bool:
        win = text[max(0, m.start() - 90) : min(len(text), m.end() + 90)]
        if level == QualificationLevel.TENTH and _DOB_MATRIC_NOISE.search(win):
            return False
        if level == QualificationLevel.DIPLOMA and _DIPLOMA_CGPA_NOISE.search(win):
            return False
        return True

    for pat, level, label in _DEGREE_KEYWORDS:
        if any(_valid_qual_match(level, m) for m in pat.finditer(text)):
            if label not in quals:
                quals.append(label)
            if level not in found_levels:
                found_levels.append(level)

    # Do not let incidental 10th/12th/diploma mentions downgrade a primary engineering/grad post
    primary_header = text[:2200]
    has_primary_eng_or_grad = any(
        lvl in found_levels
        for lvl in (QualificationLevel.BTECH, QualificationLevel.BE, QualificationLevel.ANY_GRADUATE)
    ) and bool(
        re.search(
            r"\b(b\.?\s*e\.?|b\.?\s*tech|graduate\s+engineers?|engineering\s+graduates?|"
            r"bachelor'?s\s+degree|scientist|engineer\s+trainee)\b",
            primary_header,
            re.I,
        )
    )

    if quals:
        out["educational_qualifications"] = quals
        out["required_degree"] = ", ".join(quals[:3])
        rank = [
            QualificationLevel.TENTH,
            QualificationLevel.TWELFTH,
            QualificationLevel.DIPLOMA,
            QualificationLevel.BCA,
            QualificationLevel.BSC,
            QualificationLevel.ANY_GRADUATE,
            QualificationLevel.BE,
            QualificationLevel.BTECH,
            QualificationLevel.MCA,
            QualificationLevel.MTECH,
        ]
        for lvl in rank:
            if lvl not in found_levels:
                continue
            if has_primary_eng_or_grad and lvl in (QualificationLevel.TENTH, QualificationLevel.TWELFTH, QualificationLevel.DIPLOMA):
                # Only treat 10th/12th/Diploma as min bar if no higher degree is the primary entry bar
                continue
            min_qual = lvl
            break
        if min_qual:
            out["min_qualification"] = min_qual

    branches: list[str] = []
    for pat in (_BRANCH_NAME_RE, _BRANCH_ACRONYM_RE):
        for bm in pat.finditer(text):
            val = " ".join(bm.group(1).split())
            if val.lower() not in [b.lower() for b in branches]:
                branches.append(val)
    if branches:
        out["required_specialization"] = ", ".join(branches[:4])

    return out


async def fetch_and_parse_pdf(pdf_url: str, timeout: float = 20.0) -> tuple[str, dict, bool, str]:
    """Download a notification PDF safely and extract fields.

    Returns (text_excerpt, parsed_fields, is_scanned, sha256).
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "application/pdf,*/*",
    }
    raw_bytes = b""
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            r = await client.get(pdf_url, headers=headers)
            if r.status_code == 200:
                raw_bytes = r.content
    except Exception:
        raw_bytes = b""

    if not raw_bytes:
        try:
            from curl_cffi import requests as cffi

            r2 = await asyncio.to_thread(
                lambda: cffi.get(pdf_url, headers=headers, timeout=timeout, impersonate="chrome124")
            )
            if r2.status_code == 200:
                raw_bytes = r2.content
        except Exception:
            raw_bytes = b""

    if not raw_bytes or len(raw_bytes) > MAX_PDF_BYTES:
        return "", {}, False, ""

    sha = hashlib.sha256(raw_bytes).hexdigest()
    try:
        text, is_scanned = extract_text_from_pdf_bytes(raw_bytes)
    except Exception as exc:
        log.debug("PDF parse failed for %s: %s", pdf_url, exc)
        return "", {}, False, sha

    fields = parse_notification_fields(text) if text else {}
    return text[:25000], fields, is_scanned, sha
