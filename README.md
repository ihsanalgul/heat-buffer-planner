# heat-buffer-planner

[![CI](https://github.com/ihsanalgul/heat-buffer-planner/actions/workflows/ci.yml/badge.svg)](https://github.com/ihsanalgul/heat-buffer-planner/actions/workflows/ci.yml)

Plans when a greenhouse should make heat, using hourly energy prices and a hot water buffer.
The schedule comes from a linear program; a separate check refuses any answer that breaks a physical limit.

This is a practice project, built with AI-assisted development (Claude). All prices and sites are invented.

## Example

For the sample day in `data/greenhouse.json`, heating costs 366 EUR without the buffer and 260 EUR with it.
The planner fills the buffer in the cheap night hours and uses that heat during the expensive morning.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python -m planner.demo           # prints the plan hour by hour
```

## The model

For every hour there are three unknowns: heat from electricity `e`, heat from gas `g`, and the buffer level `b`.

- **Goal:** the lowest total cost of `e` and `g`.
- **Balance:** `b[t] = b[t-1] + e[t] + g[t] - demand[t]`.
- **Limits:** both boilers have a maximum, and the level stays between zero and the capacity.
- **Last hour:** the buffer may not end lower than it started. Without this rule the solver empties it, and the
  savings look better than they are.

`scipy.optimize.linprog` (HiGHS) solves it. [docs/plan.md](docs/plan.md) has the assumptions and the decisions.

## How the code is split

| Module | Task |
| --- | --- |
| `models` | Input and output, with validation |
| `optimizer` | The linear program, behind a small interface so it can be replaced |
| `baseline` | The cost without a buffer, to compare with |
| `check` | Refuses a plan that breaks a limit or does not add up |
| `service` | Runs the steps in order |
| `store` | PostgreSQL, one row per site and start time |
| `api`, `jobs/daily` | Two ways in: HTTP, and a job that plans a folder of files |

## Run the service

```bash
docker compose up --build        # API docs: http://localhost:8000/docs
curl --json @data/greenhouse.json http://localhost:8000/plans
```

## Tests

`ruff check . && pytest`. The expected numbers in `tests/test_planning.py` can be checked by hand.
The PostgreSQL test runs when `TEST_DATABASE_URL` is set.

CI also builds the image, starts it with PostgreSQL and makes a plan through the running container.

Not done: real prices or forecasts, heat loss in the buffer, login, a load test, a deployment.
