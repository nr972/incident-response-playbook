from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from irp_app.services.seed import seed_database


def _create_incident_with_plan(client: TestClient) -> int:
    """Create a test incident and generate its plan, return incident ID."""
    incident = client.post("/api/incidents", json={
        "name": "Doc Test Breach",
        "description": "A test breach for document generation.",
        "discovery_date": "2026-03-01T12:00:00",
        "encryption_status": "unencrypted",
        "risk_of_harm_assessment": "high",
        "num_individuals": 500,
        "data_type_codes": ["pii_ssn"],
        "jurisdiction_codes": ["US-CA"],
    }).json()
    client.post(f"/api/incidents/{incident['id']}/generate-plan")
    return incident["id"]


def test_list_templates(client: TestClient, db: Session):
    response = client.get("/api/documents/templates")
    assert response.status_code == 200
    templates = response.json()
    assert len(templates) == 4
    types = {t["template_type"] for t in templates}
    assert types == {"regulator_notice", "individual_notice", "internal_doc", "privilege_protocol"}
    assert all(t["available"] for t in templates)


def test_generate_regulator_notice(client: TestClient, db: Session):
    seed_database(db)
    incident_id = _create_incident_with_plan(client)

    response = client.post("/api/documents/generate", json={
        "incident_id": incident_id,
        "template_type": "regulator_notice",
        "overrides": {"organization_name": "Test Corp"},
    })
    assert response.status_code == 200
    assert "wordprocessingml" in response.headers["content-type"]
    assert len(response.content) > 0


def test_generate_individual_notice(client: TestClient, db: Session):
    seed_database(db)
    incident_id = _create_incident_with_plan(client)

    response = client.post("/api/documents/generate", json={
        "incident_id": incident_id,
        "template_type": "individual_notice",
    })
    assert response.status_code == 200
    assert len(response.content) > 0


def test_generate_internal_doc(client: TestClient, db: Session):
    seed_database(db)
    incident_id = _create_incident_with_plan(client)

    response = client.post("/api/documents/generate", json={
        "incident_id": incident_id,
        "template_type": "internal_doc",
    })
    assert response.status_code == 200
    assert len(response.content) > 0


def test_generate_privilege_protocol(client: TestClient, db: Session):
    seed_database(db)
    incident_id = _create_incident_with_plan(client)

    response = client.post("/api/documents/generate", json={
        "incident_id": incident_id,
        "template_type": "privilege_protocol",
    })
    assert response.status_code == 200
    assert len(response.content) > 0


def test_generate_invalid_template(client: TestClient, db: Session):
    seed_database(db)
    incident_id = _create_incident_with_plan(client)

    response = client.post("/api/documents/generate", json={
        "incident_id": incident_id,
        "template_type": "nonexistent",
    })
    assert response.status_code == 400


def test_generate_invalid_incident(client: TestClient, db: Session):
    response = client.post("/api/documents/generate", json={
        "incident_id": 9999,
        "template_type": "regulator_notice",
    })
    assert response.status_code == 400


def test_generate_with_overrides(client: TestClient, db: Session):
    seed_database(db)
    incident_id = _create_incident_with_plan(client)

    response = client.post("/api/documents/generate", json={
        "incident_id": incident_id,
        "template_type": "regulator_notice",
        "overrides": {
            "organization_name": "Acme Security Inc.",
            "contact_name": "Jane Smith",
            "contact_email": "jane@acme.com",
            "remedial_actions": "We have engaged forensic investigators.",
        },
    })
    assert response.status_code == 200
    assert len(response.content) > 0
