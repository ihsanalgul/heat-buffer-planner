"""Runs only with TEST_DATABASE_URL set. In CI it always is."""

import os

import psycopg
import pytest

from helpers import request
from planner.optimizer import LinprogOptimizer
from planner.service import make_plan
from planner.store import PostgresStore

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")


def test_saving_twice_keeps_one_row_with_the_newest_plan():
    store = PostgresStore(URL)
    store.create_schema()
    store.create_schema()  # must be safe to repeat
    first = make_plan(request(), LinprogOptimizer())
    second = make_plan(request(price_eur_per_kwh=[0.05] * 24), LinprogOptimizer())
    assert first.plan_id == second.plan_id

    store.save(first)
    assert store.get(first.plan_id) == first
    store.save(second)
    assert store.get(first.plan_id) == second
    with psycopg.connect(URL) as connection:
        count = connection.execute(
            "SELECT count(*) FROM plans WHERE plan_id = %s", (first.plan_id,)
        ).fetchone()
    assert count == (1,)
