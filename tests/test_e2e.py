"""End-to-end test: full workflow from incident creation through document generation."""
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from irp_app.services.seed import seed_database


def test_full_workflow(client: TestClient, db: Session):
    """Test the complete user workflow:
    1. Seed data loads
    2. Browse jurisdictions
    3. Create incident
    4. Generate plan
    5. Update step status
    6. Generate documents
    """
    # 1. Seed data
    assert seed_database(db) is True

    # 2. Browse jurisdictions
    resp = client.get("/api/jurisdictions")
    assert resp.status_code == 200
    jurisdictions = resp.json()
    assert jurisdictions["total"] >= 5

    # Verify CA has rules and exemptions
    resp = client.get("/api/jurisdictions/US-CA")
    assert resp.status_code == 200
    ca = resp.json()
    assert len(ca["rules"]) > 0
    assert len(ca["exemptions"]) > 0

    # 3. Create incident with multiple jurisdictions
    resp = client.post("/api/incidents", json={
        "name": "E2E Test: Multi-Jurisdiction PII Breach",
        "description": "Unencrypted SSN and credit card data exposed via misconfigured S3 bucket.",
        "discovery_date": "2026-03-01T09:00:00",
        "incident_date": "2026-02-28T00:00:00",
        "encryption_status": "unencrypted",
        "risk_of_harm_assessment": "high",
        "num_individuals": 1500,
        "data_type_codes": ["pii_ssn", "financial_cc"],
        "jurisdiction_codes": ["US-CA", "US-NY", "EU-GDPR"],
    })
    assert resp.status_code == 201
    incident = resp.json()
    incident_id = incident["id"]
    assert incident["name"] == "E2E Test: Multi-Jurisdiction PII Breach"
    assert len(incident["data_types"]) == 2
    assert len(incident["jurisdictions"]) == 3

    # 4. Generate plan
    resp = client.post(f"/api/incidents/{incident_id}/generate-plan")
    assert resp.status_code == 200
    plan = resp.json()
    assert plan["total_steps"] > 0
    assert plan["summary"] is not None
    assert plan["earliest_deadline"] is not None

    # Verify multi-jurisdiction steps
    steps = plan["steps"]
    jurisdictions_in_plan = {s["jurisdiction_name"] for s in steps if s["jurisdiction_name"]}
    assert "California" in jurisdictions_in_plan
    assert "New York" in jurisdictions_in_plan
    assert "European Union (GDPR)" in jurisdictions_in_plan

    # Verify standard steps exist
    action_types = {s["action_type"] for s in steps}
    assert "internal_doc" in action_types
    assert "privilege_review" in action_types

    # 5. Update step status
    pending_step = next(s for s in steps if s["status"] == "pending")
    resp = client.put(
        f"/api/incidents/{incident_id}/plan/steps/{pending_step['id']}",
        json={"status": "completed", "notes": "Completed by legal team"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "completed"

    # 6. Generate documents
    # List templates
    resp = client.get("/api/documents/templates")
    assert resp.status_code == 200
    templates = resp.json()
    assert len(templates) == 4

    # Generate each document type
    for template in templates:
        if not template["available"]:
            continue
        resp = client.post("/api/documents/generate", json={
            "incident_id": incident_id,
            "template_type": template["template_type"],
            "overrides": {"organization_name": "E2E Test Corp"},
        })
        assert resp.status_code == 200, f"Failed for {template['template_type']}"
        assert len(resp.content) > 0


def test_encryption_exemption_workflow(client: TestClient, db: Session):
    """Test that encrypted data correctly triggers exemptions."""
    seed_database(db)

    resp = client.post("/api/incidents", json={
        "name": "E2E Test: Encrypted Data Breach",
        "discovery_date": "2026-03-01T09:00:00",
        "encryption_status": "encrypted",
        "encryption_key_compromised": False,
        "risk_of_harm_assessment": "low",
        "num_individuals": 500,
        "data_type_codes": ["pii_ssn"],
        "jurisdiction_codes": ["US-CA"],
    })
    assert resp.status_code == 201
    incident_id = resp.json()["id"]

    resp = client.post(f"/api/incidents/{incident_id}/generate-plan")
    plan = resp.json()

    # Should have steps but with exemptions applied
    assert plan["total_steps"] > 0
    exempted_steps = [s for s in plan["steps"] if s.get("exemption_applied")]
    assert len(exempted_steps) > 0


def test_contract_obligations_appear(client: TestClient, db: Session):
    """Test that contract obligations are loaded and available."""
    seed_database(db)

    resp = client.get("/api/contract-obligations")
    assert resp.status_code == 200
    contracts = resp.json()
    assert contracts["total"] == 3
    assert any(c["counterparty"] == "GlobalBank Financial Corp." for c in contracts["items"])
