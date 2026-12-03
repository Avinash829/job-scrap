"""Domain vocabularies and enums for India Government Jobs Portal."""
from __future__ import annotations

from enum import Enum


class GovtCategory(str, Enum):
    AP_GOVT = "ap_govt"
    CENTRAL_GOVT = "central_govt"
    OTHER_STATE = "other_state"
    PSU = "psu"
    AUTONOMOUS = "autonomous"


class GovtSector(str, Enum):
    IT_CS = "it_cs"
    SOFTWARE = "software"
    AI_ML = "ai_ml"
    DATA_SCIENCE = "data_science"
    CYBERSECURITY = "cybersecurity"
    BANKING = "banking"
    RAILWAYS = "railways"
    DEFENCE = "defence"
    POLICE = "police"
    ADMINISTRATION = "administration"
    ENGINEERING = "engineering"
    RESEARCH = "research"
    TEACHING = "teaching"
    HEALTHCARE = "healthcare"
    CLERICAL = "clerical"
    OTHER = "other"


class EligibilityStatus(str, Enum):
    ELIGIBLE_NOW = "eligible_now"
    POTENTIALLY_ELIGIBLE = "potentially_eligible"
    NOT_ELIGIBLE = "not_eligible"
    REQUIRES_VERIFICATION = "requires_verification"


class ApplicationStatus(str, Enum):
    UPCOMING = "upcoming"
    OPEN = "open"
    CLOSING_SOON = "closing_soon"
    CLOSED = "closed"


class QualificationLevel(str, Enum):
    TENTH = "10th"
    TWELFTH = "12th"
    DIPLOMA = "diploma"
    ANY_GRADUATE = "any_graduate"
    BTECH = "btech"
    BE = "be"
    BSC = "bsc"
    BCA = "bca"
    MCA = "mca"
    MTECH = "mtech"
    OTHER = "other"


class SourceFetchStatus(str, Enum):
    OK = "ok"
    EMPTY = "empty"
    BLOCKED_CAPTCHA = "blocked_captcha"
    BLOCKED_ROBOTS = "blocked_robots"
    INACCESSIBLE = "inaccessible"
    ERROR = "error"


class RelevanceTier(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
