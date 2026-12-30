"""Where plans are kept. Memory for tests and quick tries, PostgreSQL for the rest."""

from importlib.resources import files
from typing import Protocol
from uuid import UUID

import psycopg

from planner.models import Plan


class PlanStore(Protocol):
    def save(self, plan: Plan) -> None: ...
    def get(self, plan_id: UUID) -> Plan | None: ...
    def ping(self) -> None: ...


class MemoryStore:
    def __init__(self) -> None:
        self._plans: dict[UUID, Plan] = {}

    def save(self, plan: Plan) -> None:
        self._plans[plan.plan_id] = plan

    def get(self, plan_id: UUID) -> Plan | None:
        return self._plans.get(plan_id)

    def ping(self) -> None:
        pass


class PostgresStore:
    def __init__(self, url: str) -> None:
        self._url = url

    def _connect(self) -> psycopg.Connection:
        return psycopg.connect(self._url, connect_timeout=5)

    def create_schema(self) -> None:
        with self._connect() as connection:
            connection.execute(files("planner").joinpath("sql/schema.sql").read_text())

    def save(self, plan: Plan) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO plans (plan_id, site_id, start_at, body)
                VALUES (%s, %s, %s, %s::jsonb)
                ON CONFLICT (plan_id) DO UPDATE SET body = EXCLUDED.body, updated_at = now()
                """,
                (plan.plan_id, plan.site_id, plan.start, plan.model_dump_json()),
            )

    def get(self, plan_id: UUID) -> Plan | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT body FROM plans WHERE plan_id = %s", (plan_id,)
            ).fetchone()
        return Plan.model_validate(row[0]) if row else None

    def ping(self) -> None:
        with self._connect() as connection:
            connection.execute("SELECT 1")
