import json

from helpers import body
from planner.jobs.daily import run
from planner.optimizer import LinprogOptimizer
from planner.store import MemoryStore


def test_one_bad_file_does_not_stop_the_others(tmp_path):
    (tmp_path / "a.json").write_text("not json")
    (tmp_path / "b.json").write_text(json.dumps(body(demand_kwh=[9999] * 24)))
    (tmp_path / "c.json").write_text(json.dumps(body()))
    store = MemoryStore()
    assert run(tmp_path, LinprogOptimizer(), store) == 2
    assert len(store._plans) == 1
