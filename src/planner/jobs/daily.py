"""Plans every request file in a folder: python -m planner.jobs.daily data

One bad file does not stop the others, but the exit code tells the scheduler about it.
"""

import os
import sys
from pathlib import Path

from planner.errors import BrokenPlanError, InfeasibleError
from planner.models import PlanRequest
from planner.optimizer import LinprogOptimizer, Optimizer
from planner.service import make_plan
from planner.store import PlanStore, PostgresStore


def run(folder: Path, optimizer: Optimizer, store: PlanStore) -> int:
    """Returns the number of files that failed."""
    failed = 0
    for path in sorted(folder.glob("*.json")):
        try:
            plan = make_plan(PlanRequest.model_validate_json(path.read_text()), optimizer)
        except (ValueError, InfeasibleError, BrokenPlanError) as error:
            failed += 1
            print(f"{path.name}: failed: {error}", file=sys.stderr)
            continue
        store.save(plan)
        print(f"{path.name}: {plan.plan_id} costs {plan.cost_eur:.2f} EUR")
    return failed


if __name__ == "__main__":
    database = PostgresStore(os.environ["DATABASE_URL"])
    database.create_schema()
    sys.exit(1 if run(Path(sys.argv[1]), LinprogOptimizer(), database) else 0)
