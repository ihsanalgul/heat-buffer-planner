from planner.models import PlanRequest


def body(**changes) -> dict:
    """24 equal hours with small round numbers, so every answer can be checked by hand."""
    return {
        "site_id": "test-site",
        "start": "2026-12-01T00:00:00+01:00",
        "price_eur_per_kwh": [0.10] * 24,
        "demand_kwh": [100] * 24,
        "buffer": {"capacity_kwh": 1000, "initial_kwh": 0},
        "electric": {"max_heat_kwh": 500, "cop": 1},
        "gas": {"max_heat_kwh": 500, "price_eur_per_kwh": 0.20},
    } | changes


def request(**changes) -> PlanRequest:
    return PlanRequest.model_validate(body(**changes))
