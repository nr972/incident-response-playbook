from dataclasses import dataclass


@dataclass
class IncidentContext:
    """Snapshot of incident parameters for rule evaluation."""

    data_type_codes: set[str]
    num_individuals: int
    encryption_status: str  # encrypted, unencrypted, partial, unknown
    encryption_key_compromised: bool | None
    risk_of_harm_assessment: str | None  # high, medium, low, none, not_assessed


def matches_conditions(conditions: dict, ctx: IncidentContext) -> bool:
    """Evaluate whether a rule's conditions match the incident context.

    Logic: AND across condition keys, OR within lists.
    A rule matches if ALL specified conditions are satisfied.
    """
    # Data types: incident must involve at least one listed type (OR)
    if "data_types" in conditions:
        required_types = set(conditions["data_types"])
        if not required_types.intersection(ctx.data_type_codes):
            return False

    # Minimum individuals
    if "min_individuals" in conditions:
        if ctx.num_individuals < conditions["min_individuals"]:
            return False

    # Maximum individuals
    if "max_individuals" in conditions:
        max_val = conditions["max_individuals"]
        if max_val is not None and ctx.num_individuals > max_val:
            return False

    # Encryption status
    if "encryption_status" in conditions:
        required = conditions["encryption_status"]
        if isinstance(required, list):
            if ctx.encryption_status not in required:
                return False
        elif isinstance(required, str):
            if ctx.encryption_status != required:
                return False

    # Risk level (for GDPR-style rules)
    if "risk_level" in conditions:
        required_risk = conditions["risk_level"]
        if required_risk == "any":
            pass  # Always matches
        elif required_risk == "high":
            if ctx.risk_of_harm_assessment not in ("high",):
                return False
        elif required_risk == "medium_or_higher":
            if ctx.risk_of_harm_assessment not in ("high", "medium"):
                return False

    return True
