"""Every expected number here can be checked with a pencil."""

import random

import pytest

from helpers import request
from planner.errors import InfeasibleError
from planner.optimizer import LinprogOptimizer
from planner.service import make_plan


def plan(**changes):
    return make_plan(request(**changes), LinprogOptimizer())


def test_equal_prices_give_no_savings():
    result = plan()
    assert result.cost_eur == pytest.approx(240)  # 24 h * 100 kWh * 0.10
    assert result.savings_eur == pytest.approx(0, abs=1e-6)


def test_heat_is_made_in_the_cheap_hour_and_used_later():
    # Hour 0 is free: make 500 kWh, use 100, store 400 for hours 1 to 4.
    result = plan(price_eur_per_kwh=[0.0] + [0.10] * 23)
    assert result.schedule.electric_kwh[0] == pytest.approx(500)
    assert result.savings_eur == pytest.approx(40)  # 400 kWh * 0.10


def test_a_small_buffer_limits_the_savings():
    result = plan(
        price_eur_per_kwh=[0.0] + [0.10] * 23,
        buffer={"capacity_kwh": 150, "initial_kwh": 0},
    )
    assert result.savings_eur == pytest.approx(15)  # 150 kWh * 0.10


def test_gas_is_used_when_electricity_is_expensive():
    result = plan(price_eur_per_kwh=[0.50] * 24)
    assert sum(result.schedule.electric_kwh) == pytest.approx(0, abs=1e-6)
    assert result.cost_eur == pytest.approx(480)  # 2400 kWh * 0.20


def test_the_heat_in_the_buffer_at_the_start_is_not_free():
    result = plan(buffer={"capacity_kwh": 1000, "initial_kwh": 600})
    assert result.schedule.buffer_level_kwh[-1] >= 600 - 1e-6
    assert result.cost_eur == pytest.approx(240)


def test_a_negative_price_earns_money():
    # 1 hour at -0.10: make 500 and earn 50. The next 4 hours need nothing, 19 * 100 * 0.10 = 190.
    result = plan(price_eur_per_kwh=[-0.10] + [0.10] * 23)
    assert result.cost_eur == pytest.approx(140)


def test_too_much_demand_is_infeasible():
    with pytest.raises(InfeasibleError):
        plan(demand_kwh=[1001] * 24)


def test_a_peak_that_only_the_buffer_can_cover_has_no_baseline():
    result = plan(demand_kwh=[100] * 23 + [1200])
    assert result.cost_without_buffer_eur is None
    assert result.savings_eur is None


def test_a_buffer_never_costs_money():
    # Keeping the buffer at its start level is always allowed, so the plan is never worse.
    numbers = random.Random(1)
    for _ in range(50):
        result = plan(
            price_eur_per_kwh=[numbers.uniform(-0.1, 0.5) for _ in range(48)],
            demand_kwh=[numbers.uniform(0, 900) for _ in range(48)],
            buffer={"capacity_kwh": 1000, "initial_kwh": numbers.uniform(0, 1000)},
        )
        assert result.savings_eur >= -1e-6
