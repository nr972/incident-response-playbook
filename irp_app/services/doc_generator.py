"""Generate .docx documents from templates using docxtpl."""
import io
from datetime import datetime
from pathlib import Path

from docxtpl import DocxTemplate
from sqlalchemy.orm import Session, joinedload

from irp_app.models import Incident, ResponsePlan

TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "docx"

TEMPLATE_TYPES = {
    "regulator_notice": "Regulator Notification Letter",
    "individual_notice": "Individual Notification Letter",
    "internal_doc": "Internal Incident Documentation",
    "privilege_protocol": "Attorney-Client Privilege Protocol",
}


def get_available_templates() -> list[dict]:
    """Return list of available template types."""
    templates = []
    for key, name in TEMPLATE_TYPES.items():
        path = TEMPLATE_DIR / f"{key}.docx"
        templates.append({
            "template_type": key,
            "name": name,
            "available": path.exists(),
        })
    return templates


def _build_context(
    db: Session,
    incident_id: int,
    template_type: str,
    overrides: dict | None = None,
) -> dict:
    """Build template context from incident data."""
    incident = (
        db.query(Incident)
        .options(
            joinedload(Incident.data_types),
            joinedload(Incident.jurisdictions),
            joinedload(Incident.response_plan).joinedload(ResponsePlan.steps),
        )
        .filter(Incident.id == incident_id)
        .first()
    )
    if not incident:
        raise ValueError(f"Incident {incident_id} not found")

    # Data types description
    dt_names = []
    for idt in incident.data_types:
        if idt.data_type:
            dt_names.append(idt.data_type.name)
    data_types_desc = ", ".join(dt_names) if dt_names else "Not specified"

    # Jurisdictions list
    j_names = []
    for ij in incident.jurisdictions:
        if ij.jurisdiction:
            j_names.append(f"{ij.jurisdiction.name} ({ij.jurisdiction.code})")
    jurisdictions_list = ", ".join(j_names) if j_names else "Not specified"

    # Plan data
    plan = incident.response_plan
    plan_summary = plan.summary if plan and plan.summary else "No plan generated."

    # Deadlines table (text representation for docx)
    deadlines_lines = []
    exemptions_lines = []
    if plan and plan.steps:
        for step in plan.steps:
            j_name = step.jurisdiction.name if step.jurisdiction else "General"
            deadline_str = step.deadline.strftime("%Y-%m-%d %H:%M") if step.deadline else "N/A"
            deadlines_lines.append(
                f"Step {step.step_order}: {step.title} — {j_name} — "
                f"Deadline: {deadline_str} ({step.deadline_source})"
            )
            if step.exemption_applied:
                exemptions_lines.append(
                    f"Step {step.step_order} ({j_name}): {step.exemption_applied}"
                )

    deadlines_table = "\n".join(deadlines_lines) if deadlines_lines else "No deadlines."
    exemptions_applied = "\n".join(exemptions_lines) if exemptions_lines else "No exemptions applied."

    now = datetime.now()
    context = {
        # Common fields
        "notification_date": now.strftime("%B %d, %Y"),
        "prepared_date": now.strftime("%B %d, %Y"),
        "incident_name": incident.name,
        "discovery_date": incident.discovery_date.strftime("%B %d, %Y") if incident.discovery_date else "Unknown",
        "incident_date": incident.incident_date.strftime("%B %d, %Y") if incident.incident_date else "Unknown",
        "num_individuals": str(incident.num_individuals),
        "incident_description": incident.description or "No description provided.",
        "incident_status": incident.status,
        "data_types_description": data_types_desc,
        "jurisdictions_list": jurisdictions_list,
        "encryption_status": incident.encryption_status,
        "encryption_key_compromised": "Yes" if incident.encryption_key_compromised else "No" if incident.encryption_key_compromised is False else "Unknown",
        "risk_of_harm_assessment": incident.risk_of_harm_assessment or "Not assessed",
        "plan_summary": plan_summary,
        "deadlines_table": deadlines_table,
        "exemptions_applied": exemptions_applied,
        # User-fillable defaults
        "organization_name": "[Organization Name]",
        "contact_name": "[Contact Name]",
        "contact_title": "[Contact Title]",
        "contact_phone": "[Phone Number]",
        "contact_email": "[Email Address]",
        "contact_website": "[Website]",
        "signatory_name": "[Signatory Name]",
        "signatory_title": "[Signatory Title]",
        "recipient_name": "[Recipient Name]",
        "authority_name": "[Authority Name]",
        "authority_address": "[Authority Address]",
        "statute_name": "[Statute Name]",
        "statute_citation": "[Statute Citation]",
        "jurisdiction_name": "[Jurisdiction]",
        "remedial_actions": "[Describe remedial actions taken]",
        "recommended_actions": "[Describe recommended actions for affected individuals]",
        "classification": "CONFIDENTIAL",
        "attorney_name": "[Attorney Name]",
        "legal_analysis": "[Legal analysis to be completed by counsel]",
        "risk_assessment_detail": "[Detailed risk assessment to be completed by counsel]",
        "prepared_by": "[Preparer Name]",
    }

    # Fill jurisdiction-specific fields if single jurisdiction
    if len(incident.jurisdictions) == 1:
        j = incident.jurisdictions[0].jurisdiction
        if j:
            context["jurisdiction_name"] = j.name
            context["statute_name"] = j.statute_name or context["statute_name"]
            context["statute_citation"] = j.statute_citation or context["statute_citation"]
            context["authority_name"] = j.authority_name or context["authority_name"]
            if j.authority_email:
                context["authority_address"] = j.authority_email
            elif j.authority_url:
                context["authority_address"] = j.authority_url

    # Apply overrides
    if overrides:
        context.update(overrides)

    return context


def generate_document(
    db: Session,
    incident_id: int,
    template_type: str,
    overrides: dict | None = None,
) -> io.BytesIO:
    """Generate a .docx document and return as BytesIO."""
    if template_type not in TEMPLATE_TYPES:
        raise ValueError(f"Unknown template type: {template_type}")

    template_path = TEMPLATE_DIR / f"{template_type}.docx"
    if not template_path.exists():
        raise FileNotFoundError(
            f"Template file not found: {template_path}. "
            "Run 'python -m scripts.create_templates' to create templates."
        )

    context = _build_context(db, incident_id, template_type, overrides)

    doc = DocxTemplate(str(template_path))
    doc.render(context)

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
