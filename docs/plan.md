# Design: heat buffer planner

## Problem
(Who has it? What does it cost them?)

## The decision
For every hour: how much heat from electricity, how much from gas.

## Input
site_id, start (with time zone), horizon_hours (24 to 120),
a price and a heat demand for every hour, the buffer, the two boilers.

## Output
Heat per source and buffer level for every hour, the cost,
the cost without a buffer, the savings, the version of the model.

## Assumptions
- The buffer loses no heat.
- The prices and the demand are known and correct.
- (Add one of your own.)

## Out of scope
Machine learning, real market data, controlling real equipment.

## What if the model fails?
(You fill this in on Day 2.)
