import psycopg
from fastapi.testclient import TestClient

from helpers import body
from planner.api import create_app
from planner.models import Schedule
from planner.optimizer import LinprogOptimizer
from planner.store import MemoryStore


class WrongOptimizer:
    """A model that promises heat without making any."""

    version = "wrong"

    def solve(self, request):
        zeros = [0.0] * request.hours
        return Schedule(electric_kwh=zeros, gas_kwh=zeros, buffer_level_kwh=zeros)


class UnreachableStore(MemoryStore):
    def ping(self):
        raise psycopg.OperationalError("no connection")


def client(optimizer=None, store=None) -> TestClient:
    return TestClient(create_app(optimizer or LinprogOptimizer(), store or MemoryStore()))


def test_a_plan_can_be_made_and_read_back():
    api = client()
    made = api.post("/plans", json=body())
    assert made.status_code == 200
    assert api.get(f"/plans/{made.json()['plan_id']}").json() == made.json()


def test_a_retry_gives_the_same_plan():
    api = client()
    assert api.post("/plans", json=body()).json() == api.post("/plans", json=body()).json()


def test_errors_have_their_own_status_code():
    assert client().post("/plans", json=body(site_id="")).status_code == 422
    assert client().post("/plans", json=body(demand_kwh=[9999] * 24)).status_code == 422
    assert client().get("/plans/6f0a1c52-3f0e-4a55-9d0e-2b9a1f3f7c11").status_code == 404


def test_a_wrong_answer_of_the_model_is_not_saved():
    store = MemoryStore()
    assert client(WrongOptimizer(), store).post("/plans", json=body()).status_code == 503
    assert store._plans == {}


def test_health_and_metrics():
    assert client().get("/health/ready").status_code == 200
    down = client(store=UnreachableStore())
    assert down.get("/health/ready").status_code == 503
    assert down.get("/health/live").status_code == 200
    api = client()
    api.post("/plans", json=body())
    assert 'plan_requests_total{result="ok"} 1.0' in api.get("/metrics").text
