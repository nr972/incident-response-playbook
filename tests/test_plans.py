from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from irp_app.services.seed import seed_database


def _create_incident_and_plan(client: TestClient) -> tuple[int, dict]:
    """Create a test incident and generate its plan."""
    incident = client.post("/api/incidents", json={
        "name": "Plan Test Breach",
        "discovery_date": "2026-03-01T12:00:00",
        "encryption_status": "unencrypted",
        "risk_of_harm_assessment": "high",
        "num_individuals": 1000,
        "data_type_codes": ["pii_ssn", "financial_cc"],
        "jurisdiction_codes": ["US-CA", "EU-GDPR"],
    }).json()

    plan = client.post(f"/api/incidents/{incident['id']}/generate-plan").json()
    return incident["id"], plan


def test_generate_plan(client: TestClient, db: Session):
    seed_database(db)
    incident_id, plan = _create_incident_and_plan(client)
    assert plan["incident_id"] == incident_id
    assert plan["total_steps"] > 0
    assert len(plan["steps"]) > 0
    assert plan["summary"] is not None


def test_get_plan(client: TestClient, db: Session):
    seed_database(db)
    incident_id, _ = _create_incident_and_plan(client)
    response = client.get(f"/api/incidents/{incident_id}/plan")
    assert response.status_code == 200
    plan = response.json()
    assert plan["total_steps"] > 0


def test_update_step_status(client: TestClient, db: Session):
    seed_database(db)
    incident_id, plan = _create_incident_and_plan(client)

    # Find a pending step
    pending_step = next(s for s in plan["steps"] if s["status"] == "pending")

    response = client.put(
        f"/api/incidents/{incident_id}/plan/steps/{pending_step['id']}",
        json={"status": "completed", "notes": "Done by legal team"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["notes"] == "Done by legal team"


def test_regenerate_plan(client: TestClient, db: Session):
    seed_database(db)
    incident_id, plan1 = _create_incident_and_plan(client)

    # Regenerate
    plan2 = client.post(f"/api/incidents/{incident_id}/generate-plan").json()
    assert plan2["total_steps"] > 0

    # Get plan should return a valid plan
    response = client.get(f"/api/incidents/{incident_id}/plan")
    assert response.status_code == 200
    assert response.json()["total_steps"] > 0


def test_plan_not_found(client: TestClient, db: Session):
    seed_database(db)
    response = client.get("/api/incidents/9999/plan")
    assert response.status_code == 404
