"""The HTTP layer: turns requests into plans and errors into status codes."""

import logging
import os
from uuid import UUID

import psycopg
from fastapi import FastAPI, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, generate_latest

from planner.errors import BrokenPlanError, InfeasibleError
from planner.models import Plan, PlanRequest
from planner.optimizer import LinprogOptimizer, Optimizer
from planner.service import make_plan
from planner.store import MemoryStore, PlanStore, PostgresStore

log = logging.getLogger("planner")


def create_app(optimizer: Optimizer, store: PlanStore) -> FastAPI:
    app = FastAPI(title="Heat buffer planner")
    registry = CollectorRegistry()
    requests = Counter("plan_requests", "Plan requests by result", ["result"], registry=registry)

    @app.post("/plans")
    def create_plan(request: PlanRequest) -> Plan:
        try:
            plan = make_plan(request, optimizer)
        except InfeasibleError as error:
            requests.labels("infeasible").inc()
            raise HTTPException(422, str(error)) from error
        except BrokenPlanError as error:
            # Not the caller's fault. Better no plan than a wrong one.
            requests.labels("broken").inc()
            log.error("plan for %s refused: %s", request.site_id, error)
            raise HTTPException(503, "the model gave no usable plan") from error
        store.save(plan)
        requests.labels("ok").inc()
        return plan

    @app.get("/plans/{plan_id}")
    def read_plan(plan_id: UUID) -> Plan:
        plan = store.get(plan_id)
        if plan is None:
            raise HTTPException(404, "plan not found")
        return plan

    @app.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready")
    def ready() -> dict[str, str]:
        try:
            store.ping()
        except psycopg.Error as error:
            raise HTTPException(503, "database not reachable") from error
        return {"status": "ok"}

    @app.get("/metrics")
    def metrics() -> Response:
        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)

    return app


def app_from_environment() -> FastAPI:
    """Used by uvicorn. Without DATABASE_URL, plans are kept in memory only."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        return create_app(LinprogOptimizer(), MemoryStore())
    store = PostgresStore(url)
    store.create_schema()
    return create_app(LinprogOptimizer(), store)
