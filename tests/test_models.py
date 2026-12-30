import pytest
from pydantic import ValidationError

from helpers import body, request
from planner.models import PlanRequest, plan_id_for


@pytest.mark.parametrize(
    "changes",
    [
        {"start": "2026-12-01T00:00:00"},  # no time zone
        {"price_eur_per_kwh": [0.1] * 23, "demand_kwh": [100] * 23},  # less than a day
        {"price_eur_per_kwh": [0.1] * 25},  # not the same length as the demand
        {"demand_kwh": [-1] + [100] * 23},
        {"buffer": {"capacity_kwh": 100, "initial_kwh": 101}},
        {"electric": {"max_heat_kwh": 500, "cop": 0}},
    ],
)
def test_bad_input_is_refused(changes):
    with pytest.raises(ValidationError):
        PlanRequest.model_validate(body(**changes))


def test_a_negative_price_is_allowed():
    assert request(price_eur_per_kwh=[-0.05] * 24).price_eur_per_kwh[0] == -0.05


def test_same_moment_in_another_time_zone_gives_the_same_id():
    amsterdam = request()
    utc = request(start="2026-11-30T23:00:00Z")
    assert plan_id_for("a", amsterdam.start) == plan_id_for("a", utc.start)
    assert plan_id_for("a", amsterdam.start) != plan_id_for("b", utc.start)
