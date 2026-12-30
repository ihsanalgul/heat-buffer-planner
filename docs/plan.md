# Design: heat buffer planner

## Problem
A greenhouse needs heat every hour, but the price of electricity changes every hour.
Making heat at the moment it is needed means paying the high prices too.

## The decision
For every hour: how much heat from electricity, how much from gas.

## Input
site_id, start (with time zone), a price and a heat demand for every hour (24 to 120 hours),
the buffer, the two boilers.

## Output
Heat per source and buffer level for every hour, the cost,
the cost without a buffer, the savings, the version of the model.

## Assumptions
- The buffer loses no heat.
- The prices and the demand are known and correct.
- A boiler can run at any level between zero and its maximum. A boiler with a minimum level
  would need whole-number variables, so another kind of model.

## Decisions
- **Linear program:** cost and limits are all linear, so the answer is the real optimum and takes
  milliseconds. The price is that on/off behaviour does not fit.
- **The model is behind an interface:** the tests can use a wrong model on purpose.
- **The id follows from site and start time:** a retry replaces the plan instead of adding a second one.
  The price is that older versions of a plan are not kept.

## Out of scope
Machine learning, real market data, controlling real equipment.

## What if the model fails?
- No plan is possible: the caller gets 422 with the reason.
- The solver stops, takes longer than 10 seconds, or gives an answer that breaks a limit: the caller
  gets 503 and nothing is saved. An old plan stays available. Better no plan than a wrong one.
