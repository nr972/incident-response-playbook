"""Create .docx templates programmatically using python-docx.

Run: python -m scripts.create_templates

This avoids Word XML run-splitting issues that break Jinja2 tags when
templates are created manually in Word.
"""
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

TEMPLATE_DIR = Path(__file__).parent.parent / "irp_app" / "templates" / "docx"


def _add_heading(doc: Document, text: str, level: int = 0) -> None:
    h = doc.add_heading(text, level=level)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER


def _add_field(doc: Document, label: str, variable: str) -> None:
    """Add a labeled field with a Jinja2 variable placeholder."""
    p = doc.add_paragraph()
    run_label = p.add_run(f"{label}: ")
    run_label.bold = True
    p.add_run("{{" + variable + "}}")


def _add_body(doc: Document, variable: str) -> None:
    doc.add_paragraph("{{" + variable + "}}")


def create_regulator_notice() -> None:
    doc = Document()
    _add_heading(doc, "Data Breach Notification to Regulatory Authority")
    doc.add_paragraph("")

    _add_field(doc, "Date", "notification_date")
    _add_field(doc, "To", "authority_name")
    _add_field(doc, "Authority Address", "authority_address")
    doc.add_paragraph("")

    doc.add_paragraph("RE: Notification of Data Breach Pursuant to {{statute_citation}}")
    doc.add_paragraph("")

    doc.add_paragraph("Dear {{authority_name}},")
    doc.add_paragraph("")

    doc.add_paragraph(
        "We are writing to notify you of a data security incident involving personal "
        "information, as required under {{statute_name}} ({{statute_citation}})."
    )
    doc.add_paragraph("")

    _add_heading(doc, "Incident Details", level=2)
    _add_field(doc, "Incident Name", "incident_name")
    _add_field(doc, "Date of Discovery", "discovery_date")
    _add_field(doc, "Date of Incident", "incident_date")
    _add_field(doc, "Number of Individuals Affected", "num_individuals")
    _add_field(doc, "Jurisdiction", "jurisdiction_name")
    doc.add_paragraph("")

    _add_heading(doc, "Data Types Involved", level=2)
    _add_body(doc, "data_types_description")
    doc.add_paragraph("")

    _add_heading(doc, "Description of the Incident", level=2)
    _add_body(doc, "incident_description")
    doc.add_paragraph("")

    _add_heading(doc, "Remedial Actions Taken", level=2)
    _add_body(doc, "remedial_actions")
    doc.add_paragraph("")

    _add_heading(doc, "Contact Information", level=2)
    _add_field(doc, "Contact Person", "contact_name")
    _add_field(doc, "Title", "contact_title")
    _add_field(doc, "Phone", "contact_phone")
    _add_field(doc, "Email", "contact_email")
    doc.add_paragraph("")

    doc.add_paragraph("Respectfully submitted,")
    doc.add_paragraph("")
    _add_field(doc, "Signature", "signatory_name")
    _add_field(doc, "Title", "signatory_title")
    _add_field(doc, "Organization", "organization_name")

    path = TEMPLATE_DIR / "regulator_notice.docx"
    doc.save(str(path))
    print(f"Created: {path}")


def create_individual_notice() -> None:
    doc = Document()
    _add_heading(doc, "Notice of Data Breach")
    doc.add_paragraph("")

    _add_field(doc, "Date", "notification_date")
    doc.add_paragraph("")

    doc.add_paragraph("Dear {{recipient_name}},")
    doc.add_paragraph("")

    doc.add_paragraph(
        "We are writing to inform you of a data security incident that may have "
        "involved your personal information. We take the privacy and security of "
        "your information very seriously and want to provide you with details about "
        "the incident and the steps we are taking."
    )
    doc.add_paragraph("")

    _add_heading(doc, "What Happened", level=2)
    _add_body(doc, "incident_description")
    doc.add_paragraph("")

    _add_heading(doc, "What Information Was Involved", level=2)
    _add_body(doc, "data_types_description")
    doc.add_paragraph("")

    _add_heading(doc, "What We Are Doing", level=2)
    _add_body(doc, "remedial_actions")
    doc.add_paragraph("")

    _add_heading(doc, "What You Can Do", level=2)
    _add_body(doc, "recommended_actions")
    doc.add_paragraph("")

    _add_heading(doc, "For More Information", level=2)
    doc.add_paragraph(
        "If you have any questions or concerns, please contact us at:"
    )
    _add_field(doc, "Phone", "contact_phone")
    _add_field(doc, "Email", "contact_email")
    _add_field(doc, "Website", "contact_website")
    doc.add_paragraph("")

    doc.add_paragraph("Sincerely,")
    doc.add_paragraph("")
    _add_field(doc, "Name", "signatory_name")
    _add_field(doc, "Title", "signatory_title")
    _add_field(doc, "Organization", "organization_name")

    path = TEMPLATE_DIR / "individual_notice.docx"
    doc.save(str(path))
    print(f"Created: {path}")


def create_internal_doc() -> None:
    doc = Document()
    _add_heading(doc, "Internal Incident Documentation")
    doc.add_paragraph("")

    _add_field(doc, "Document Date", "notification_date")
    _add_field(doc, "Classification", "classification")
    doc.add_paragraph("")

    _add_heading(doc, "Incident Summary", level=2)
    _add_field(doc, "Incident Name", "incident_name")
    _add_field(doc, "Date of Discovery", "discovery_date")
    _add_field(doc, "Date of Incident", "incident_date")
    _add_field(doc, "Status", "incident_status")
    _add_field(doc, "Number of Individuals Affected", "num_individuals")
    doc.add_paragraph("")

    _add_heading(doc, "Affected Jurisdictions", level=2)
    _add_body(doc, "jurisdictions_list")
    doc.add_paragraph("")

    _add_heading(doc, "Data Types Involved", level=2)
    _add_body(doc, "data_types_description")
    doc.add_paragraph("")

    _add_heading(doc, "Encryption Status", level=2)
    _add_field(doc, "Encryption", "encryption_status")
    _add_field(doc, "Key Compromised", "encryption_key_compromised")
    doc.add_paragraph("")

    _add_heading(doc, "Risk Assessment", level=2)
    _add_field(doc, "Risk of Harm", "risk_of_harm_assessment")
    doc.add_paragraph("")

    _add_heading(doc, "Incident Description", level=2)
    _add_body(doc, "incident_description")
    doc.add_paragraph("")

    _add_heading(doc, "Response Plan Summary", level=2)
    _add_body(doc, "plan_summary")
    doc.add_paragraph("")

    _add_heading(doc, "Notification Deadlines", level=2)
    _add_body(doc, "deadlines_table")
    doc.add_paragraph("")

    _add_heading(doc, "Exemptions Applied", level=2)
    _add_body(doc, "exemptions_applied")
    doc.add_paragraph("")

    _add_heading(doc, "Prepared By", level=2)
    _add_field(doc, "Name", "prepared_by")
    _add_field(doc, "Date", "prepared_date")

    path = TEMPLATE_DIR / "internal_doc.docx"
    doc.save(str(path))
    print(f"Created: {path}")


def create_privilege_protocol() -> None:
    doc = Document()
    _add_heading(doc, "Attorney-Client Privileged Communication")
    doc.add_paragraph("")

    p = doc.add_paragraph()
    run = p.add_run(
        "PRIVILEGED AND CONFIDENTIAL — ATTORNEY-CLIENT PRIVILEGE / "
        "ATTORNEY WORK PRODUCT DOCTRINE"
    )
    run.bold = True
    run.font.size = Pt(11)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("")

    _add_field(doc, "Date", "notification_date")
    _add_field(doc, "Prepared for", "attorney_name")
    _add_field(doc, "Re", "incident_name")
    doc.add_paragraph("")

    _add_heading(doc, "Purpose", level=2)
    doc.add_paragraph(
        "This memorandum is prepared at the direction of legal counsel for the "
        "purpose of providing a legal assessment of the data security incident "
        "described herein. This document is protected by the attorney-client "
        "privilege and the work product doctrine."
    )
    doc.add_paragraph("")

    _add_heading(doc, "Factual Background", level=2)
    _add_body(doc, "incident_description")
    doc.add_paragraph("")

    _add_heading(doc, "Legal Obligations Analysis", level=2)
    _add_body(doc, "legal_analysis")
    doc.add_paragraph("")

    _add_heading(doc, "Applicable Statutes and Deadlines", level=2)
    _add_body(doc, "deadlines_table")
    doc.add_paragraph("")

    _add_heading(doc, "Exemptions and Defenses", level=2)
    _add_body(doc, "exemptions_applied")
    doc.add_paragraph("")

    _add_heading(doc, "Recommended Actions", level=2)
    _add_body(doc, "recommended_actions")
    doc.add_paragraph("")

    _add_heading(doc, "Risk Assessment", level=2)
    _add_body(doc, "risk_assessment_detail")
    doc.add_paragraph("")

    doc.add_paragraph("Prepared by:")
    _add_field(doc, "Attorney", "attorney_name")
    _add_field(doc, "Firm/Organization", "organization_name")
    _add_field(doc, "Date", "prepared_date")

    path = TEMPLATE_DIR / "privilege_protocol.docx"
    doc.save(str(path))
    print(f"Created: {path}")


def main() -> None:
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
    create_regulator_notice()
    create_individual_notice()
    create_internal_doc()
    create_privilege_protocol()
    print(f"\nAll templates created in {TEMPLATE_DIR}")


if __name__ == "__main__":
    main()
