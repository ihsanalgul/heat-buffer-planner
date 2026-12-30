"""Prints one plan as a table: python -m planner.demo [request.json]"""

import sys
from pathlib import Path

from planner.models import PlanRequest
from planner.optimizer import LinprogOptimizer
from planner.service import make_plan


def main(path: str = "data/greenhouse.json") -> None:
    request = PlanRequest.model_validate_json(Path(path).read_text())
    plan = make_plan(request, LinprogOptimizer())
    print("hour  price  demand  electric    gas  buffer")
    rows = zip(
        request.price_eur_per_kwh,
        request.demand_kwh,
        plan.schedule.electric_kwh,
        plan.schedule.gas_kwh,
        plan.schedule.buffer_level_kwh,
        strict=True,
    )
    for hour, (price, demand, electric, gas, level) in enumerate(rows):
        print(f"{hour:4d}  {price:5.2f}  {demand:6.0f}  {electric:8.0f}  {gas:5.0f}  {level:6.0f}")
    print(f"cost with buffer:    {plan.cost_eur:8.2f} EUR")
    if plan.savings_eur is None:
        print("without a buffer the demand cannot be met")
    else:
        print(f"cost without buffer: {plan.cost_without_buffer_eur:8.2f} EUR")
        print(f"savings:             {plan.savings_eur:8.2f} EUR")


if __name__ == "__main__":
    main(*sys.argv[1:2])
