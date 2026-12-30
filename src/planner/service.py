"""Puts the steps together. Knows nothing about HTTP or PostgreSQL."""

from planner.baseline import cost_without_buffer
from planner.check import check_schedule
from planner.errors import InfeasibleError
from planner.models import Plan, PlanRequest, Schedule, plan_id_for
from planner.optimizer import Optimizer


def cost_of(request: PlanRequest, schedule: Schedule) -> float:
    electric = sum(
        heat * price / request.electric.cop
        for heat, price in zip(schedule.electric_kwh, request.price_eur_per_kwh, strict=True)
    )
    return electric + sum(schedule.gas_kwh) * request.gas.price_eur_per_kwh


def make_plan(request: PlanRequest, optimizer: Optimizer) -> Plan:
    schedule = optimizer.solve(request)
    check_schedule(request, schedule)
    # The cost is calculated here, not taken from the model.
    cost = cost_of(request, schedule)
    try:
        baseline = cost_without_buffer(request)
    except InfeasibleError:
        baseline = None
    return Plan(
        plan_id=plan_id_for(request.site_id, request.start),
        site_id=request.site_id,
        start=request.start,
        model_version=optimizer.version,
        schedule=schedule,
        cost_eur=cost,
        cost_without_buffer_eur=baseline,
        savings_eur=None if baseline is None else baseline - cost,
    )
