"""Rule engine tests covering the 6 key scenarios from the plan."""

from datetime import datetime

from sqlalchemy.orm import Session

from irp_app.models import Incident, IncidentDataType, IncidentJurisdiction
from irp_app.rules.engine import generate_plan
from irp_app.services.seed import seed_database


def _create_incident(
    db: Session,
    data_type_codes: list[str],
    jurisdiction_codes: list[str],
    num_individuals: int = 1000,
    encryption_status: str = "unencrypted",
    encryption_key_compromised: bool | None = None,
    risk_of_harm_assessment: str = "high",
) -> Incident:
    """Helper to create a test incident with M2M relationships."""
    from irp_app.models import DataType, Jurisdiction

    incident = Incident(
        name="Test Incident",
        description="Test breach",
        discovery_date=datetime(2026, 3, 1, 12, 0, 0),
        encryption_status=encryption_status,
        encryption_key_compromised=encryption_key_compromised,
        risk_of_harm_assessment=risk_of_harm_assessment,
        num_individuals=num_individuals,
    )
    db.add(incident)
    db.flush()

    for code in data_type_codes:
        dt = db.query(DataType).filter_by(code=code).one()
        db.add(IncidentDataType(incident_id=incident.id, data_type_id=dt.id))

    for code in jurisdiction_codes:
        j = db.query(Jurisdiction).filter_by(code=code).one()
        db.add(IncidentJurisdiction(incident_id=incident.id, jurisdiction_id=j.id))

    db.commit()

    # Re-query with eager loading
    from sqlalchemy.orm import joinedload

    return (
        db.query(Incident)
        .options(
            joinedload(Incident.data_types).joinedload(IncidentDataType.data_type),
            joinedload(Incident.jurisdictions).joinedload(IncidentJurisdiction.jurisdiction),
            joinedload(Incident.contract_obligations),
        )
        .filter(Incident.id == incident.id)
        .one()
    )


def test_scenario_1_single_state_pii_unencrypted(db: Session):
    """Single US state, PII (SSN), 1000 individuals, unencrypted.
    Expects: authority + individual notification for California.
    """
    seed_database(db)
    incident = _create_incident(
        db,
        data_type_codes=["pii_ssn"],
        jurisdiction_codes=["US-CA"],
        num_individuals=1000,
        encryption_status="unencrypted",
    )

    plan = generate_plan(db, incident)
    assert plan.total_steps > 0

    action_types = {s.action_type for s in plan.steps}
    assert "notify_authority" in action_types
    assert "notify_individuals" in action_types
    assert "internal_doc" in action_types
    assert "privilege_review" in action_types

    # CA AG notification should be present (1000 > 500 threshold)
    authority_steps = [s for s in plan.steps if s.action_type == "notify_authority"]
    assert len(authority_steps) >= 1

    # No exemptions should be applied for pending steps
    pending_steps = [s for s in plan.steps if s.status == "pending"]
    for step in pending_steps:
        assert step.exemption_applied is None


def test_scenario_2_encrypted_key_not_compromised(db: Session):
    """Same as scenario 1 but data is encrypted and key not compromised.
    Expects: encryption safe harbor exemption (full exemption for US states).
    """
    seed_database(db)
    incident = _create_incident(
        db,
        data_type_codes=["pii_ssn"],
        jurisdiction_codes=["US-CA"],
        num_individuals=1000,
        encryption_status="encrypted",
        encryption_key_compromised=False,
    )

    plan = generate_plan(db, incident)

    # Should have exemption noted steps
    exemption_steps = [s for s in plan.steps if s.action_type == "exemption_noted"]
    assert len(exemption_steps) >= 1

    # Should NOT have pending notify_authority or notify_individuals steps
    pending_notify = [
        s for s in plan.steps
        if s.action_type in ("notify_authority", "notify_individuals") and s.status == "pending"
    ]
    assert len(pending_notify) == 0


def test_scenario_3_multi_jurisdiction(db: Session):
    """Multi-jurisdiction: CA + NY + GDPR, SSN breach, 1000 individuals.
    Expects: separate notification tracks for each jurisdiction with different deadlines.
    """
    seed_database(db)
    incident = _create_incident(
        db,
        data_type_codes=["pii_ssn", "financial_cc"],
        jurisdiction_codes=["US-CA", "US-NY", "EU-GDPR"],
        num_individuals=1000,
        encryption_status="unencrypted",
        risk_of_harm_assessment="high",
    )

    plan = generate_plan(db, incident)

    # Should have notification steps for all 3 jurisdictions
    authority_steps = [s for s in plan.steps if s.action_type == "notify_authority"]
    jurisdictions_notified = {s.jurisdiction.code for s in authority_steps if s.jurisdiction}
    assert "US-CA" in jurisdictions_notified
    assert "US-NY" in jurisdictions_notified
    assert "EU-GDPR" in jurisdictions_notified

    # GDPR should have the tightest deadline (72 hours)
    gdpr_steps = [s for s in authority_steps if s.jurisdiction and s.jurisdiction.code == "EU-GDPR"]
    ca_steps = [s for s in authority_steps if s.jurisdiction and s.jurisdiction.code == "US-CA"]
    assert gdpr_steps[0].deadline < ca_steps[0].deadline


def test_scenario_4_small_number_below_ag_threshold(db: Session):
    """Small number (100 individuals) in CA (AG threshold: 500).
    Expects: individual notification but NO authority notification.
    """
    seed_database(db)
    incident = _create_incident(
        db,
        data_type_codes=["pii_ssn"],
        jurisdiction_codes=["US-CA"],
        num_individuals=100,
        encryption_status="unencrypted",
    )

    plan = generate_plan(db, incident)

    # Should have individual notification
    individual_steps = [s for s in plan.steps if s.action_type == "notify_individuals" and s.status == "pending"]
    assert len(individual_steps) >= 1

    # CA AG notification requires 500+, so authority step should NOT exist
    # (The individual notification rule has require_authority_notification: false,
    #  and the AG rule requires min_individuals: 500 which doesn't match)
    authority_steps = [
        s for s in plan.steps
        if s.action_type == "notify_authority" and s.jurisdiction and s.jurisdiction.code == "US-CA" and s.status == "pending"
    ]
    assert len(authority_steps) == 0


def test_scenario_5_phi_breach(db: Session):
    """PHI breach in California.
    Expects: notification triggered because PHI is a covered data type in CA.
    """
    seed_database(db)
    incident = _create_incident(
        db,
        data_type_codes=["phi"],
        jurisdiction_codes=["US-CA"],
        num_individuals=600,
        encryption_status="unencrypted",
    )

    plan = generate_plan(db, incident)

    # PHI is a covered data type for CA, so notifications should fire
    notify_steps = [
        s for s in plan.steps
        if s.action_type in ("notify_authority", "notify_individuals") and s.status == "pending"
    ]
    assert len(notify_steps) >= 1


def test_scenario_6_risk_of_harm_none_gdpr(db: Session):
    """GDPR breach where risk assessment is 'none'.
    Expects: authority notification but individual notification exempted.
    """
    seed_database(db)
    incident = _create_incident(
        db,
        data_type_codes=["pii_email"],
        jurisdiction_codes=["EU-GDPR"],
        num_individuals=100,
        encryption_status="unencrypted",
        risk_of_harm_assessment="none",
    )

    plan = generate_plan(db, incident)

    # Authority notification should still happen (GDPR always requires it unless
    # unlikely to result in risk, but the "any" risk_level rule still matches)
    authority_steps = [
        s for s in plan.steps
        if s.action_type == "notify_authority" and s.status == "pending"
    ]
    assert len(authority_steps) >= 1

    # Individual notification should be exempted (risk_of_harm exemption with
    # "authority_only" effect). The high-risk individual notification rule
    # won't match because risk_level is "high" but assessment is "none".
    individual_pending = [
        s for s in plan.steps
        if s.action_type == "notify_individuals" and s.status == "pending"
    ]
    assert len(individual_pending) == 0


def test_plan_steps_sorted_by_deadline(db: Session):
    """Plan steps should be sorted by deadline (earliest first)."""
    seed_database(db)
    incident = _create_incident(
        db,
        data_type_codes=["pii_ssn"],
        jurisdiction_codes=["US-CA", "EU-GDPR"],
        num_individuals=1000,
        encryption_status="unencrypted",
        risk_of_harm_assessment="high",
    )

    plan = generate_plan(db, incident)
    deadlines = [s.deadline for s in plan.steps]
    assert deadlines == sorted(deadlines)


def test_plan_regeneration_replaces_old_plan(db: Session):
    """Generating a plan twice should replace the old one."""
    seed_database(db)
    incident = _create_incident(
        db,
        data_type_codes=["pii_ssn"],
        jurisdiction_codes=["US-CA"],
        num_individuals=1000,
        encryption_status="unencrypted",
    )

    plan1 = generate_plan(db, incident)
    plan1_steps = len(plan1.steps)
    assert plan1_steps > 0

    plan2 = generate_plan(db, incident)
    assert plan2.total_steps > 0

    # Only one plan should exist for this incident
    from irp_app.models import ResponsePlan
    plans = db.query(ResponsePlan).filter_by(incident_id=incident.id).all()
    assert len(plans) == 1
