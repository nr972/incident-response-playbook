from irp_app.models import Exemption
from irp_app.rules.matcher import IncidentContext


def evaluate_exemption(exemption: Exemption, ctx: IncidentContext) -> bool:
    """Determine if an exemption applies to the given incident context.

    Returns True if the exemption conditions are met (i.e., the exemption applies).
    """
    conditions = exemption.conditions or {}
    exemption_type = exemption.exemption_type

    if exemption_type == "encryption_safe_harbor":
        return _check_encryption_safe_harbor(conditions, ctx)
    elif exemption_type == "small_number":
        return _check_small_number(conditions, ctx)
    elif exemption_type == "risk_of_harm":
        return _check_risk_of_harm(conditions, ctx)
    elif exemption_type == "good_faith_acquisition":
        # Good-faith acquisition is a factual determination, not automatable.
        # We never auto-apply it; it's informational only.
        return False

    return False


def _check_encryption_safe_harbor(conditions: dict, ctx: IncidentContext) -> bool:
    """Data was encrypted AND the encryption key was not compromised."""
    if conditions.get("requires_encryption"):
        if ctx.encryption_status != "encrypted":
            return False
    if conditions.get("requires_key_not_compromised"):
        if ctx.encryption_key_compromised is True:
            return False
        # If unknown (None), don't grant the safe harbor
        if ctx.encryption_key_compromised is None:
            return False
    return True


def _check_small_number(conditions: dict, ctx: IncidentContext) -> bool:
    """Number of affected individuals is below the threshold."""
    max_individuals = conditions.get("max_individuals")
    if max_individuals is not None:
        return ctx.num_individuals < max_individuals
    return False


def _check_risk_of_harm(conditions: dict, ctx: IncidentContext) -> bool:
    """Risk assessment indicates no/low risk to individuals."""
    if conditions.get("requires_risk_assessment"):
        standard = conditions.get("assessment_standard", "")
        if standard == "unlikely_to_result_in_risk":
            return ctx.risk_of_harm_assessment in ("none", "low")
        elif standard == "no_reasonable_likelihood":
            return ctx.risk_of_harm_assessment == "none"
    return False
