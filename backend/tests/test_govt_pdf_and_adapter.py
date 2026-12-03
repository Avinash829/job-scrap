"""Tests for Govt PDF extraction and base adapter parsing."""
from __future__ import annotations

import pymupdf

from app.govt.adapters.base import GovtAdapter, parse_indian_date
from app.govt.domain.entities import SourceConfig
from app.govt.domain.enums import GovtCategory, GovtSector, QualificationLevel
from app.govt.pdf.extractor import extract_text_from_pdf_bytes, parse_notification_fields


def _build_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 50), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_pdf_text_and_field_extraction():
    sample = (
        "INDIAN SPACE RESEARCH ORGANISATION\n"
        "Advt. No: ISRO/ICRB/02/2026\n"
        "Post: Scientist/Engineer 'SC' (Computer Science)\n"
        "Total Vacancies: 65\n"
        "Qualification: B.E. / B.Tech in Computer Science and Engineering.\n"
        "Final year students are eligible to apply subject to degree completion.\n"
        "Maximum Age Limit: 28 years\n"
        "Age relaxation: 5 years for SC/ST, 3 years for OBC\n"
        "Pay Level-10 (Rs. 56,100 - 1,77,500)\n"
        "Opening Date: 01-12-2026\n"
        "Closing Date: 21-12-2026\n"
        "Application Fee: Rs. 250\n"
        "Selection Process: Written Test and Interview\n"
        "Freshers can apply\n"
    )
    pdf_bytes = _build_pdf_bytes(sample)
    text, scanned = extract_text_from_pdf_bytes(pdf_bytes)
    assert not scanned
    assert "ISRO/ICRB/02/2026" in text

    fields = parse_notification_fields(text)
    assert fields["notification_number"] == "ISRO/ICRB/02/2026"
    assert fields["vacancies_count"] == 65
    assert fields["min_qualification"] == QualificationLevel.BE
    assert "Computer Science" in fields["required_specialization"]
    assert fields["final_year_eligible"] is True
    assert fields["max_age"] == 28
    assert fields["salary_min"] == 56100
    assert fields["salary_max"] == 177500
    assert fields["closing_date"].day == 21
    assert fields["closing_date"].month == 12
    assert fields["experience_min_years"] == 0.0


def test_scanned_pdf_detection():
    doc = pymupdf.open()
    doc.new_page()  # blank page simulating image-only scan with no selectable text
    raw = doc.tobytes()
    doc.close()

    text, scanned = extract_text_from_pdf_bytes(raw)
    assert scanned is True
    assert text == ""


def test_indian_date_formats():
    assert parse_indian_date("Last date: 15-12-2026").day == 15
    assert parse_indian_date("Closes on 05 Jan 2027").year == 2027
    assert parse_indian_date("invalid") is None


def test_adapter_extract_notice_links():
    cfg = SourceConfig(
        id="isro",
        name="ISRO",
        group="E",
        url="https://www.isro.gov.in/Careers.html",
        recruitment_url="https://www.isro.gov.in/Careers.html",
        category=GovtCategory.CENTRAL_GOVT,
        default_sector=GovtSector.RESEARCH,
        organization="ISRO",
    )

    class DummyAdapter(GovtAdapter):
        source_id = "isro"

        async def fetch_notices(self):
            return []

    adapter = DummyAdapter(cfg)
    html = """
    <html><body>
      <table>
        <tr>
          <td>Recruitment of Scientist/Engineer Computer Science - Advt 2026</td>
          <td>18-12-2026</td>
          <td><a href="/media_isro/pdf/icrb_2026.pdf">Download Notification PDF</a></td>
        </tr>
        <tr>
          <td>Annual Tender Notice for Stationery</td>
          <td><a href="/tender.pdf">Tender PDF</a></td>
        </tr>
      </table>
    </body></html>
    """
    notices = adapter.extract_notice_links(html, cfg.recruitment_url)
    assert len(notices) == 1
    assert notices[0].pdf_url == "https://www.isro.gov.in/media_isro/pdf/icrb_2026.pdf"
    assert notices[0].sector == GovtSector.IT_CS
    assert notices[0].is_technical is True


def test_matriculation_dob_and_pronoun_it_not_misclassified():
    text = (
        "RAC invites online applications from graduate engineers for Scientist 'B' in "
        "Computer Science and Engineering. Mention it carefully when submitting. "
        "Wherever CGPA in a degree / diploma is awarded, conversion applies. "
        "Candidates must submit Date of Birth (Matriculation certificate) on verification."
    )
    fields = parse_notification_fields(text)
    assert fields["min_qualification"] == QualificationLevel.BE
    assert "it" not in (fields.get("required_specialization") or "").lower().split(", ")



def test_dob_matriculation_and_lowercase_it_not_misclassified():
    text = (
        "RAC invites online applications from graduate engineers for Scientist 'B' in DRDO.\n"
        "Candidates who have appeared in their final semester examinations may apply and "
        "submit the degree/provisional degree certificate on or before 31 Jul 2026.\n"
        "Note: When it is required, submit attested certificates regarding Date of Birth (Matriculation / 10th).\n"
        "Wherever CGPA in a degree / diploma is awarded, conversion formula applies.\n"
        "Disciplines: Computer Science and Engineering.\n"
    )
    fields = parse_notification_fields(text)
    assert fields["min_qualification"] == QualificationLevel.BE
    assert fields["final_year_eligible"] is True
    assert fields["qualification_cutoff_date"].year == 2026
    assert "it" not in (fields.get("required_specialization") or "").lower().split(", ")

