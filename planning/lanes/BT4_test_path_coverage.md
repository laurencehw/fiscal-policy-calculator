# Lane BT4: let the test path express what the blind test had to exclude (pre-registration)

Entered 2026-12-11 on the same owner go-ahead as BT1-BT3.

Three lines of CBO's 2027 volume were not runnable only because a reason string did not exist: option 63 (tariffs: `create_policy_from_score` has no tariff shape), alternative 48.2 (a payroll tax on all compensation: no benefits base) and option 44 (a surtax on retirement account balances: no balance distribution).

## What the lane does
- **Tariff shape.** Route a `CBOScore` with a uniform tariff rate to the existing `TariffPolicy`, with every input stated by the source. No trade constant changes.
- **Compensation base.** Only if a published compensation series exists for the scored vintage (CBO's own wages-and-salaries and supplements paths). Otherwise recorded as not buildable.
- **Retirement balances.** Not attempted: no distribution in the tree. Recorded.

## What it must not do
No existing row may move: holdout JSON, dashboard, donor matrix and all presets byte-identical. Options 63 and 48.2 of the 2027 volume do **not** enter the blind battery afterwards; their figures have been read. They may be scored and published as *not blind*, in their own line.

## Prediction
None for the two 2027 figures; the tariff module's documented rows run 36-49% from their targets, so a large gap on option 63 is the expected outcome.

## Outturn
To be appended.
