from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from irp_app.services.seed import seed_database


def test_list_jurisdictions(client: TestClient, db: Session):
    seed_database(db)
    response = client.get("/api/jurisdictions")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 10
    assert len(data["items"]) == 10


def test_list_jurisdictions_filter_by_country(client: TestClient, db: Session):
    seed_database(db)
    response = client.get("/api/jurisdictions", params={"country": "US"})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 6  # CA, NY, TX, FL, IL, MA
    for item in data["items"]:
        assert item["country"] == "US"


def test_list_jurisdictions_search(client: TestClient, db: Session):
    seed_database(db)
    response = client.get("/api/jurisdictions", params={"search": "california"})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["code"] == "US-CA"


def test_get_jurisdiction_detail(client: TestClient, db: Session):
    seed_database(db)
    response = client.get("/api/jurisdictions/US-CA")
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == "US-CA"
    assert data["name"] == "California"
    assert data["statute_citation"] == "Cal. Civ. Code \u00a7 1798.82"
    assert data["notification_deadline_days"] == 15
    assert len(data["rules"]) == 2
    assert len(data["exemptions"]) == 2
    assert len(data["data_type_thresholds"]) >= 7


def test_get_jurisdiction_detail_gdpr(client: TestClient, db: Session):
    seed_database(db)
    response = client.get("/api/jurisdictions/EU-GDPR")
    assert response.status_code == 200
    data = response.json()
    assert data["notification_deadline_hours"] == 72
    assert len(data["rules"]) == 2
    assert len(data["exemptions"]) == 1
    assert data["exemptions"][0]["exemption_type"] == "risk_of_harm"


def test_get_jurisdiction_not_found(client: TestClient, db: Session):
    seed_database(db)
    response = client.get("/api/jurisdictions/US-ZZ")
    assert response.status_code == 404


def test_list_data_types(client: TestClient, db: Session):
    seed_database(db)
    response = client.get("/api/data-types")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 13


def test_list_data_types_filter_by_category(client: TestClient, db: Session):
    seed_database(db)
    response = client.get("/api/data-types", params={"category": "Financial"})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    for item in data["items"]:
        assert item["category"] == "Financial"
