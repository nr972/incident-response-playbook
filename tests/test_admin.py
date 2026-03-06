from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from irp_app.services.seed import seed_database


def _jurisdiction_payload(code: str = "US-OH", name: str = "Ohio") -> dict:
    return {
        "jurisdiction": {
            "code": code,
            "name": name,
            "country": "US",
            "subdivision": name,
            "statute_name": f"{name} Information Protection Act",
            "statute_citation": f"{name} Stat. § 501.171",
            "notification_deadline_days": 30,
            "deadline_trigger": "discovery",
            "authority_name": f"{name} AG",
            "individual_notice_required": True,
            "authority_notice_required": True,
        },
        "rules": [
            {
                "name": f"{name} breach notification",
                "rule_type": "notification",
                "priority": 50,
                "conditions": {"data_types": ["pii_ssn"], "encryption_status": "unencrypted"},
                "actions": {"require_authority_notification": True, "require_individual_notification": True},
            },
        ],
        "exemptions": [
            {
                "name": f"{name} encryption safe harbor",
                "exemption_type": "encryption_safe_harbor",
                "conditions": {"encryption_required": True, "key_not_compromised": True},
                "effect": "full_exemption",
                "statute_reference": f"{name} Stat. § 501.171(9)",
            },
        ],
        "data_type_thresholds": [
            {"data_type_code": "pii_ssn", "triggers_notification": True},
        ],
    }


def test_create_jurisdiction(client: TestClient, db: Session):
    seed_database(db)  # Need data types in DB for thresholds
    payload = _jurisdiction_payload()
    response = client.post("/api/admin/jurisdictions", json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result["code"] == "US-OH"
    assert result["name"] == "Ohio"


def test_create_duplicate_jurisdiction(client: TestClient, db: Session):
    seed_database(db)
    payload = _jurisdiction_payload()
    client.post("/api/admin/jurisdictions", json=payload)
    response = client.post("/api/admin/jurisdictions", json=payload)
    assert response.status_code == 409


def test_update_jurisdiction(client: TestClient, db: Session):
    seed_database(db)
    payload = _jurisdiction_payload()
    client.post("/api/admin/jurisdictions", json=payload)

    update = payload["jurisdiction"].copy()
    update["name"] = "Ohio (Updated)"
    response = client.put("/api/admin/jurisdictions/US-OH", json=update)
    assert response.status_code == 200
    assert response.json()["name"] == "Ohio (Updated)"


def test_delete_jurisdiction(client: TestClient, db: Session):
    seed_database(db)
    payload = _jurisdiction_payload()
    client.post("/api/admin/jurisdictions", json=payload)

    response = client.delete("/api/admin/jurisdictions/US-OH")
    assert response.status_code == 200

    # Verify deleted
    response = client.get("/api/jurisdictions/US-OH")
    assert response.status_code == 404


def test_delete_nonexistent(client: TestClient, db: Session):
    response = client.delete("/api/admin/jurisdictions/XX-YY")
    assert response.status_code == 404


def test_jurisdiction_with_rules_and_exemptions(client: TestClient, db: Session):
    seed_database(db)
    payload = _jurisdiction_payload()
    client.post("/api/admin/jurisdictions", json=payload)

    # Verify rules and exemptions via jurisdiction detail
    response = client.get("/api/jurisdictions/US-OH")
    assert response.status_code == 200
    detail = response.json()
    assert len(detail["rules"]) == 1
    assert detail["rules"][0]["name"] == "Ohio breach notification"
    assert len(detail["exemptions"]) == 1
    assert detail["exemptions"][0]["exemption_type"] == "encryption_safe_harbor"
