import math

import pytest

from helpers import request
from planner.check import check_schedule
from planner.errors import BrokenPlanError
from planner.models import Schedule


def schedule(electric=None, gas=None, level=None) -> Schedule:
    """A correct plan for the test site, with the given columns replaced."""
    return Schedule(
        electric_kwh=electric or [100.0] * 24,
        gas_kwh=gas or [0.0] * 24,
        buffer_level_kwh=level or [0.0] * 24,
    )


def test_a_correct_plan_passes():
    check_schedule(request(), schedule())


@pytest.mark.parametrize(
    "broken",
    [
        schedule(electric=[100.0] * 23),  # an hour is missing
        schedule(electric=[600.0] + [100.0] * 23, level=[500.0] * 24),  # more than the maximum
        schedule(electric=[200.0] * 24, gas=[-100.0] * 24),  # negative heat
        schedule(electric=[math.nan] * 24),
        schedule(level=[50.0] * 24),  # heat from nowhere
        schedule(electric=[500.0] * 3 + [100.0] * 21, level=[400.0, 800.0] + [1200.0] * 22),
    ],
)
def test_a_broken_plan_is_refused(broken):
    with pytest.raises(BrokenPlanError):
        check_schedule(request(), broken)


def test_a_plan_that_empties_the_buffer_is_refused():
    site = request(buffer={"capacity_kwh": 1000, "initial_kwh": 100})
    with pytest.raises(BrokenPlanError, match="lower than it started"):
        check_schedule(site, schedule(electric=[0.0] + [100.0] * 23))
