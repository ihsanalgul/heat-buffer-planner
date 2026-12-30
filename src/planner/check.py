"""Do not trust the model: check its answer against the physical limits before using it."""

import math

from planner.errors import BrokenPlanError
from planner.models import PlanRequest, Schedule

TOLERANCE = 1e-3  # kWh; solvers work with rounded numbers


def check_schedule(request: PlanRequest, schedule: Schedule) -> None:
    columns = {
        "electric heat": (schedule.electric_kwh, request.electric.max_heat_kwh),
        "gas heat": (schedule.gas_kwh, request.gas.max_heat_kwh),
        "buffer level": (schedule.buffer_level_kwh, request.buffer.capacity_kwh),
    }
    for name, (values, maximum) in columns.items():
        if len(values) != request.hours:
            raise BrokenPlanError(f"{name}: {len(values)} values for {request.hours} hours")
        for hour, value in enumerate(values):
            if not math.isfinite(value) or not -TOLERANCE <= value <= maximum + TOLERANCE:
                raise BrokenPlanError(f"hour {hour}: {name} {value} is not in 0..{maximum}")

    level = request.buffer.initial_kwh
    for hour in range(request.hours):
        made = schedule.electric_kwh[hour] + schedule.gas_kwh[hour]
        expected = level + made - request.demand_kwh[hour]
        level = schedule.buffer_level_kwh[hour]
        if abs(level - expected) > TOLERANCE:
            raise BrokenPlanError(f"hour {hour}: level {level:.3f}, expected {expected:.3f}")

    if level < request.buffer.initial_kwh - TOLERANCE:
        raise BrokenPlanError("the buffer ends lower than it started")
