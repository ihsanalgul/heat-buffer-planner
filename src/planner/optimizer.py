"""The model: a linear program that finds the cheapest way to meet the demand.

For every hour t there are three unknowns, all in kWh of heat:
    e[t]  heat from electricity
    g[t]  heat from gas
    b[t]  buffer level at the end of the hour

Minimise   sum of  e[t] * price[t] / cop  +  g[t] * gas_price
subject to b[t] = b[t-1] + e[t] + g[t] - demand[t]      (heat is not lost)
           0 <= e[t] <= electric maximum
           0 <= g[t] <= gas maximum
           0 <= b[t] <= capacity
           b[last] >= b[start]
"""

from typing import Protocol

import numpy as np
from scipy.optimize import linprog

from planner.errors import BrokenPlanError, InfeasibleError
from planner.models import PlanRequest, Schedule

INFEASIBLE = 2  # status code of scipy's linprog


class Optimizer(Protocol):
    """The service only knows this interface, so the model can be replaced."""

    version: str

    def solve(self, request: PlanRequest) -> Schedule: ...


class LinprogOptimizer:
    version = "linprog-1"

    def __init__(self, time_limit_seconds: float = 10) -> None:
        self.time_limit_seconds = time_limit_seconds

    def solve(self, request: PlanRequest) -> Schedule:
        n = request.hours
        start_level = request.buffer.initial_kwh

        cost = np.concatenate(
            [
                np.array(request.price_eur_per_kwh) / request.electric.cop,
                np.full(n, request.gas.price_eur_per_kwh),
                np.zeros(n),  # storing heat is free
            ]
        )

        # The balance with all unknowns on the left: -e[t] - g[t] + b[t] - b[t-1] = -demand[t]
        identity = np.eye(n)
        previous_hour = np.eye(n, k=-1)
        balance = np.hstack([-identity, -identity, identity - previous_hour])
        right_side = -np.array(request.demand_kwh, dtype=float)
        right_side[0] += start_level  # the first hour has no b[t-1]

        # Without a minimum for the last hour, the solver empties the buffer at the end:
        # it sees no value in stored heat, and the savings would look better than they are.
        level_bounds = [(0, request.buffer.capacity_kwh)] * (n - 1)
        level_bounds.append((start_level, request.buffer.capacity_kwh))
        bounds = (
            [(0, request.electric.max_heat_kwh)] * n
            + [(0, request.gas.max_heat_kwh)] * n
            + level_bounds
        )

        result = linprog(
            cost,
            A_eq=balance,
            b_eq=right_side,
            bounds=bounds,
            method="highs",
            options={"time_limit": self.time_limit_seconds},
        )
        if result.status == INFEASIBLE:
            raise InfeasibleError("the boilers and the buffer cannot meet the demand")
        if result.status != 0:
            raise BrokenPlanError(f"the solver stopped: {result.message}")

        electric, gas, level = np.split(result.x, 3)
        return Schedule(
            electric_kwh=electric.tolist(),
            gas_kwh=gas.tolist(),
            buffer_level_kwh=level.tolist(),
        )
