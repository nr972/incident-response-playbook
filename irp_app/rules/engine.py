from sqlalchemy.orm import Session

from irp_app.models import (
    ContractObligation,
    Exemption,
    Incident,
    IncidentContractObligation,
    Jurisdiction,
    ResponsePlan,
    RuleDefinition,
)
from irp_app.rules.exemptions import evaluate_exemption
from irp_app.rules.matcher import IncidentContext, matches_conditions
from irp_app.rules.plan_builder import build_response_plan


def generate_plan(db: Session, incident: Incident) -> ResponsePlan:
    """Run the rule engine against an incident and generate a response plan.

    Steps:
    1. Build incident context
    2. For each jurisdiction, find matching rules (ignoring encryption for matching,
       since encryption is handled as an exemption)
    3. Evaluate exemptions per jurisdiction
    4. Build the response plan with plan steps
    """
    # Build context from incident
    ctx = IncidentContext(
        data_type_codes={idt.data_type.code for idt in incident.data_types},
        num_individuals=incident.num_individuals,
        encryption_status=incident.encryption_status,
        encryption_key_compromised=incident.encryption_key_compromised,
        risk_of_harm_assessment=incident.risk_of_harm_assessment,
    )

    # Build a context that ignores encryption for rule matching purposes.
    # Encryption is an exemption (safe harbor), not a rule filter.
    # Rules specify encryption_status: "unencrypted" to mean "this rule applies
    # to unencrypted data", but if data IS encrypted, we still want to match
    # the rule so we can then apply the encryption safe harbor exemption.
    ctx_for_matching = IncidentContext(
        data_type_codes=ctx.data_type_codes,
        num_individuals=ctx.num_individuals,
        encryption_status="unencrypted",  # Always match as if unencrypted
        encryption_key_compromised=ctx.encryption_key_compromised,
        risk_of_harm_assessment=ctx.risk_of_harm_assessment,
    )

    # Get jurisdictions for this incident
    jurisdictions = [ij.jurisdiction for ij in incident.jurisdictions]

    # Match rules per jurisdiction (using encryption-ignored context)
    matched_rules: list[tuple[Jurisdiction, RuleDefinition]] = []
    for jurisdiction in jurisdictions:
        rules = (
            db.query(RuleDefinition)
            .filter(
                RuleDefinition.jurisdiction_id == jurisdiction.id,
                RuleDefinition.is_active.is_(True),
            )
            .order_by(RuleDefinition.priority.desc())
            .all()
        )
        for rule in rules:
            if matches_conditions(rule.conditions, ctx_for_matching):
                matched_rules.append((jurisdiction, rule))

    # Evaluate exemptions per jurisdiction (using real context with actual encryption status)
    applied_exemptions: dict[int, list[Exemption]] = {}
    for jurisdiction in jurisdictions:
        exemptions = (
            db.query(Exemption)
            .filter(
                Exemption.jurisdiction_id == jurisdiction.id,
                Exemption.is_active.is_(True),
            )
            .all()
        )
        applicable = [e for e in exemptions if evaluate_exemption(e, ctx)]
        if applicable:
            applied_exemptions[jurisdiction.id] = applicable

    # Get contract obligations for this incident
    contract_obligations: list[ContractObligation] = []
    obligation_links = (
        db.query(IncidentContractObligation)
        .filter(IncidentContractObligation.incident_id == incident.id)
        .all()
    )
    for link in obligation_links:
        contract_obligations.append(link.contract_obligation)

    # Delete existing plan if regenerating
    existing_plan = (
        db.query(ResponsePlan)
        .filter(ResponsePlan.incident_id == incident.id)
        .first()
    )
    if existing_plan:
        db.delete(existing_plan)
        db.flush()

    # Build the plan
    plan = build_response_plan(
        incident_id=incident.id,
        discovery_date=incident.discovery_date,
        matched_rules=matched_rules,
        applied_exemptions=applied_exemptions,
        contract_obligations=contract_obligations,
    )

    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan
