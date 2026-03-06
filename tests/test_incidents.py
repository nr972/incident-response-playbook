from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from irp_app.services.seed import seed_database


def _create_test_incident(client: TestClient) -> dict:
    return client.post("/api/incidents", json={
        "name": "Test Breach",
        "description": "SSN data exposed",
        "discovery_date": "2026-03-01T12:00:00",
        "encryption_status": "unencrypted",
        "num_individuals": 1000,
        "data_type_codes": ["pii_ssn"],
        "jurisdiction_codes": ["US-CA", "US-NY"],
    }).json()


def test_create_incident(client: TestClient, db: Session):
    seed_database(db)
    response = client.post("/api/incidents", json={
        "name": "Test Breach",
        "description": "SSN data exposed",
        "discovery_date": "2026-03-01T12:00:00",
        "encryption_status": "unencrypted",
        "num_individuals": 1000,
        "data_type_codes": ["pii_ssn", "financial_cc"],
        "jurisdiction_codes": ["US-CA"],
    })
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Breach"
    assert data["num_individuals"] == 1000
    assert len(data["data_types"]) == 2
    assert len(data["jurisdictions"]) == 1
    assert data["has_plan"] is False


def test_list_incidents(client: TestClient, db: Session):
    seed_database(db)
    _create_test_incident(client)
    response = client.get("/api/incidents")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1


def test_get_incident(client: TestClient, db: Session):
    seed_database(db)
    created = _create_test_incident(client)
    response = client.get(f"/api/incidents/{created['id']}")
    assert response.status_code == 200
    assert response.json()["name"] == "Test Breach"


def test_update_incident(client: TestClient, db: Session):
    seed_database(db)
    created = _create_test_incident(client)
    response = client.put(f"/api/incidents/{created['id']}", json={
        "name": "Updated Breach",
        "status": "active",
    })
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Breach"
    assert response.json()["status"] == "active"


def test_delete_incident(client: TestClient, db: Session):
    seed_database(db)
    created = _create_test_incident(client)
    response = client.delete(f"/api/incidents/{created['id']}")
    assert response.status_code == 200
    assert response.json()["deleted"] is True

    # Verify deleted
    response = client.get(f"/api/incidents/{created['id']}")
    assert response.status_code == 404


def test_incident_not_found(client: TestClient, db: Session):
    response = client.get("/api/incidents/9999")
    assert response.status_code == 404
