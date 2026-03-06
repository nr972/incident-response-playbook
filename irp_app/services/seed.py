import json
from pathlib import Path

from sqlalchemy.orm import Session

from irp_app.models import (
    ContractObligation,
    DataType,
    Exemption,
    Jurisdiction,
    JurisdictionDataTypeThreshold,
    RuleDefinition,
)

SEED_FILE = Path(__file__).parent.parent.parent / "data" / "sample" / "seed.json"
CONTRACTS_FILE = Path(__file__).parent.parent.parent / "data" / "sample" / "contracts.json"


def seed_database(db: Session) -> bool:
    """Load seed data if DB is empty. Returns True if seeded."""
    if db.query(Jurisdiction).first():
        return False

    data = json.loads(SEED_FILE.read_text())

    # Insert data types first
    dt_map: dict[str, int] = {}
    for dt in data["data_types"]:
        obj = DataType(**dt)
        db.add(obj)
        db.flush()
        dt_map[obj.code] = obj.id

    # Insert jurisdictions
    j_map: dict[str, int] = {}
    for j in data["jurisdictions"]:
        obj = Jurisdiction(**j)
        db.add(obj)
        db.flush()
        j_map[obj.code] = obj.id

    # Insert rules (replace jurisdiction_code with jurisdiction_id)
    for r in data["rules"]:
        r = dict(r)
        jcode = r.pop("jurisdiction_code")
        r["jurisdiction_id"] = j_map[jcode]
        db.add(RuleDefinition(**r))

    # Insert exemptions
    for e in data["exemptions"]:
        e = dict(e)
        jcode = e.pop("jurisdiction_code")
        e["jurisdiction_id"] = j_map[jcode]
        db.add(Exemption(**e))

    # Insert data type thresholds
    for t in data["data_type_thresholds"]:
        t = dict(t)
        jcode = t.pop("jurisdiction_code")
        dtcode = t.pop("data_type_code")
        t["jurisdiction_id"] = j_map[jcode]
        t["data_type_id"] = dt_map[dtcode]
        db.add(JurisdictionDataTypeThreshold(**t))

    # Insert contract obligations from separate file
    if CONTRACTS_FILE.exists():
        contracts = json.loads(CONTRACTS_FILE.read_text())
        for c in contracts:
            db.add(ContractObligation(**c))

    db.commit()
    return True
