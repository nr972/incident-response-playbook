from sqlalchemy.orm import Session

from irp_app.models import DataType, Exemption, Jurisdiction, JurisdictionDataTypeThreshold, RuleDefinition
from irp_app.services.seed import seed_database


def test_seed_populates_database(db: Session):
    result = seed_database(db)
    assert result is True

    jurisdictions = db.query(Jurisdiction).all()
    assert len(jurisdictions) == 10

    codes = {j.code for j in jurisdictions}
    assert {"US-CA", "US-NY", "US-TX", "EU-GDPR", "UK"}.issubset(codes)
    assert {"US-FL", "US-IL", "US-MA", "CA-PIPEDA", "AU-NDB"}.issubset(codes)


def test_seed_populates_data_types(db: Session):
    seed_database(db)
    data_types = db.query(DataType).all()
    assert len(data_types) == 13

    categories = {dt.category for dt in data_types}
    assert "PII" in categories
    assert "PHI" in categories
    assert "Financial" in categories
    assert "Credentials" in categories
    assert "Biometric" in categories


def test_seed_populates_rules(db: Session):
    seed_database(db)
    rules = db.query(RuleDefinition).all()
    assert len(rules) >= 9  # At least 9 rules in seed data

    # CA should have 2 rules (individual + AG threshold)
    ca = db.query(Jurisdiction).filter_by(code="US-CA").one()
    ca_rules = db.query(RuleDefinition).filter_by(jurisdiction_id=ca.id).all()
    assert len(ca_rules) == 2


def test_seed_populates_exemptions(db: Session):
    seed_database(db)
    exemptions = db.query(Exemption).all()
    assert len(exemptions) >= 6

    # CA should have encryption + good-faith exemptions
    ca = db.query(Jurisdiction).filter_by(code="US-CA").one()
    ca_exemptions = db.query(Exemption).filter_by(jurisdiction_id=ca.id).all()
    types = {e.exemption_type for e in ca_exemptions}
    assert "encryption_safe_harbor" in types
    assert "good_faith_acquisition" in types


def test_seed_populates_thresholds(db: Session):
    seed_database(db)
    thresholds = db.query(JurisdictionDataTypeThreshold).all()
    assert len(thresholds) > 0

    # GDPR should cover all data types
    gdpr = db.query(Jurisdiction).filter_by(code="EU-GDPR").one()
    gdpr_thresholds = db.query(JurisdictionDataTypeThreshold).filter_by(jurisdiction_id=gdpr.id).all()
    assert len(gdpr_thresholds) >= 13


def test_seed_is_idempotent(db: Session):
    result1 = seed_database(db)
    assert result1 is True

    result2 = seed_database(db)
    assert result2 is False

    # Should still have same number of jurisdictions
    assert db.query(Jurisdiction).count() == 10
