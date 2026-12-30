"""What it costs without a buffer: every hour, use the cheapest source first."""

from planner.errors import InfeasibleError
from planner.models import PlanRequest


def cost_without_buffer(request: PlanRequest) -> float:
    total = 0.0
    for hour, (price, demand) in enumerate(
        zip(request.price_eur_per_kwh, request.demand_kwh, strict=True)
    ):
        sources = sorted(
            [
                (price / request.electric.cop, request.electric.max_heat_kwh),
                (request.gas.price_eur_per_kwh, request.gas.max_heat_kwh),
            ]
        )
        missing = demand
        for cost_per_kwh, maximum in sources:
            heat = min(missing, maximum)
            total += heat * cost_per_kwh
            missing -= heat
        if missing > 1e-6:
            raise InfeasibleError(f"hour {hour}: {missing:.1f} kWh short without a buffer")
    return total
