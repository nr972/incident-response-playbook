from datetime import datetime, timedelta

from irp_app.models import (
    ContractObligation,
    Exemption,
    Jurisdiction,
    PlanStep,
    ResponsePlan,
    RuleDefinition,
)


def build_response_plan(
    incident_id: int,
    discovery_date: datetime,
    matched_rules: list[tuple[Jurisdiction, RuleDefinition]],
    applied_exemptions: dict[int, list[Exemption]],  # jurisdiction_id -> exemptions
    contract_obligations: list[ContractObligation],
) -> ResponsePlan:
    """Build a ResponsePlan with PlanSteps from matched rules and exemptions.

    Strictest-wins: shortest deadline prevails when multiple rules match for same action.
    """
    steps: list[PlanStep] = []
    step_order = 0

    # Track what we've already added per jurisdiction to avoid duplicates
    # Key: (jurisdiction_id, action_type)
    added_actions: dict[tuple[int, str], PlanStep] = {}

    for jurisdiction, rule in matched_rules:
        actions = rule.actions or {}
        j_exemptions = applied_exemptions.get(jurisdiction.id, [])

        # Determine exemption effects
        exemption_effects = {e.effect for e in j_exemptions}
        exemption_names = [e.name for e in j_exemptions]

        is_fully_exempt = "full_exemption" in exemption_effects
        is_authority_only = "authority_only" in exemption_effects

        if is_fully_exempt:
            # Add an informational step noting the exemption
            step_order += 1
            steps.append(PlanStep(
                step_order=step_order,
                jurisdiction_id=jurisdiction.id,
                action_type="exemption_noted",
                title=f"{jurisdiction.name}: Notification exempt",
                description=f"Exemption applies: {', '.join(exemption_names)}. "
                            f"No notification required under {jurisdiction.statute_name}.",
                deadline=discovery_date,
                deadline_source="statute",
                statute_reference=jurisdiction.statute_citation,
                status="completed",
                exemption_applied=", ".join(exemption_names),
            ))
            continue

        # Calculate deadline
        deadline = _calculate_deadline(jurisdiction, discovery_date)

        # Authority notification
        if actions.get("require_authority_notification"):
            key = (jurisdiction.id, "notify_authority")
            existing = added_actions.get(key)
            if existing is None or deadline < existing.deadline:
                step_order += 1
                step = PlanStep(
                    step_order=step_order,
                    jurisdiction_id=jurisdiction.id,
                    action_type="notify_authority",
                    title=f"Notify {jurisdiction.authority_name or jurisdiction.name + ' authority'}",
                    description=_build_authority_description(jurisdiction, rule),
                    deadline=deadline,
                    deadline_source="statute",
                    statute_reference=jurisdiction.statute_citation,
                    status="pending",
                )
                if existing:
                    steps.remove(existing)
                steps.append(step)
                added_actions[key] = step

        # Individual notification
        if actions.get("require_individual_notification") and not is_authority_only:
            key = (jurisdiction.id, "notify_individuals")
            existing = added_actions.get(key)
            if existing is None or deadline < existing.deadline:
                step_order += 1
                step = PlanStep(
                    step_order=step_order,
                    jurisdiction_id=jurisdiction.id,
                    action_type="notify_individuals",
                    title=f"Notify affected individuals ({jurisdiction.name})",
                    description=_build_individual_description(jurisdiction, rule),
                    deadline=deadline,
                    deadline_source="statute",
                    statute_reference=jurisdiction.statute_citation,
                    status="pending",
                )
                if existing:
                    steps.remove(existing)
                steps.append(step)
                added_actions[key] = step
        elif is_authority_only and actions.get("require_individual_notification"):
            # Note that individual notice was exempted
            step_order += 1
            steps.append(PlanStep(
                step_order=step_order,
                jurisdiction_id=jurisdiction.id,
                action_type="exemption_noted",
                title=f"{jurisdiction.name}: Individual notice exempt",
                description=f"Individual notification exempt ({', '.join(exemption_names)}). "
                            f"Authority notification still required.",
                deadline=discovery_date,
                deadline_source="statute",
                status="completed",
                exemption_applied=", ".join(exemption_names),
            ))

    # Add contract obligation steps
    for contract in contract_obligations:
        step_order += 1
        contract_deadline = discovery_date + timedelta(hours=contract.notification_deadline_hours)
        steps.append(PlanStep(
            step_order=step_order,
            action_type="contract_review",
            title=f"Notify {contract.counterparty} (contract: {contract.contract_name})",
            description=f"Contractual notification required via {contract.notification_method}. "
                        f"Contact: {contract.contact_info or 'See contract'}. "
                        f"{contract.special_requirements or ''}".strip(),
            deadline=contract_deadline,
            deadline_source="contract",
            status="pending",
        ))

    # Add standard steps (always included)
    step_order += 1
    steps.append(PlanStep(
        step_order=step_order,
        action_type="internal_doc",
        title="Document incident internally",
        description="Create internal incident documentation including timeline, scope, "
                    "affected systems, remediation steps, and team members involved.",
        deadline=discovery_date + timedelta(hours=24),
        deadline_source="best_practice",
        status="pending",
    ))

    step_order += 1
    steps.append(PlanStep(
        step_order=step_order,
        action_type="privilege_review",
        title="Engage outside counsel / privilege protocol",
        description="Consider engaging outside counsel to direct the investigation under "
                    "attorney-client privilege. All communications about the incident should "
                    "be reviewed for privilege implications.",
        deadline=discovery_date + timedelta(hours=4),
        deadline_source="best_practice",
        status="pending",
    ))

    # Sort steps by deadline
    steps.sort(key=lambda s: s.deadline)

    # Reassign step_order after sorting
    for i, step in enumerate(steps, 1):
        step.step_order = i

    # Calculate plan summary
    active_steps = [s for s in steps if s.status == "pending"]
    earliest = min((s.deadline for s in active_steps), default=None)
    latest = max((s.deadline for s in active_steps), default=None)

    plan = ResponsePlan(
        incident_id=incident_id,
        summary=_build_plan_summary(steps, matched_rules),
        total_steps=len(steps),
        earliest_deadline=earliest,
        latest_deadline=latest,
    )
    plan.steps = steps
    return plan


def _calculate_deadline(jurisdiction: Jurisdiction, discovery_date: datetime) -> datetime:
    """Calculate absolute deadline from jurisdiction requirements."""
    if jurisdiction.notification_deadline_hours:
        return discovery_date + timedelta(hours=jurisdiction.notification_deadline_hours)
    elif jurisdiction.notification_deadline_days:
        return discovery_date + timedelta(days=jurisdiction.notification_deadline_days)
    else:
        # Default: 30 days if no specific deadline
        return discovery_date + timedelta(days=30)


def _build_authority_description(jurisdiction: Jurisdiction, rule: RuleDefinition) -> str:
    parts = [f"Notify {jurisdiction.authority_name or 'the supervisory authority'}."]
    if jurisdiction.authority_email:
        parts.append(f"Contact: {jurisdiction.authority_email}")
    if jurisdiction.authority_url:
        parts.append(f"Portal: {jurisdiction.authority_url}")

    required_content = (rule.actions or {}).get("required_content", [])
    if required_content:
        parts.append("Required content: " + ", ".join(required_content))

    additional = (rule.actions or {}).get("notify_additional_agencies", [])
    if additional:
        parts.append("Also notify: " + ", ".join(additional))

    return " ".join(parts)


def _build_individual_description(jurisdiction: Jurisdiction, rule: RuleDefinition) -> str:
    parts = [f"Notify affected individuals in {jurisdiction.name}."]

    required_content = (rule.actions or {}).get("required_content", [])
    if required_content:
        parts.append("Required content: " + ", ".join(required_content))

    content_reqs = jurisdiction.content_requirements
    if content_reqs and isinstance(content_reqs, dict):
        elements = content_reqs.get("required_elements", [])
        if elements:
            parts.append("Jurisdiction requires: " + ", ".join(elements))

    return " ".join(parts)


def _build_plan_summary(steps: list[PlanStep], matched_rules: list) -> str:
    action_steps = [s for s in steps if s.status == "pending"]
    exempt_steps = [s for s in steps if s.exemption_applied]
    jurisdictions = {r[0].name for r in matched_rules}

    parts = [f"Response plan covering {len(jurisdictions)} jurisdiction(s): {', '.join(sorted(jurisdictions))}."]
    parts.append(f"{len(action_steps)} action(s) required.")
    if exempt_steps:
        parts.append(f"{len(exempt_steps)} exemption(s) applied.")

    return " ".join(parts)
