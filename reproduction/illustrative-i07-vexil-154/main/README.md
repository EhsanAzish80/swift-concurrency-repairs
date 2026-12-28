# I07 · Vexil #154: continuation resumed inside a mutex that onCancel also takes

Operator: Ehsan Azish (by hand). Runner and probes written by Claude (AI assistant). This is an operator-executed run, not an AI-executed run, not an independent human classification and not author approval.

Parent `0e608b5394e0bcfe2a469c82fdc255cd964c7a6e` (upstream commit that added the failing test), repair `8a7dd58dfca8652bfd140edef03174985b42a03b` (first parent verified). Only `Sources/Vexil/Utilities/AsyncCurrentValue.swift` differs. Vexil's own Package.resolved on both trees. Schedule frozen before the first invocation (SHA-256 in `run-meta.json`). One `swift test` process per row, Swift Testing only, 150 s bound, no retries.

## Counts per cell (observations only)

| Scenario | Method | Revision | Attempts run | Outcomes |
| --- | --- | --- | --- | --- |
| P-progress | `I07Probes/racingWithProgress()` | parent | 5 | timeout (killed at 150 s) 5 |
| P-progress | `I07Probes/racingWithProgress()` | repair | 5 | passed 5 |
| U-control | `I07Probes/sequentialUpdateThenCancel()` | parent | 5 | passed 5 |
| U-control | `I07Probes/sequentialUpdateThenCancel()` | repair | 5 | passed 5 |
| U-target | `AsyncCurrentValueTests/` | parent | 5 | timeout (killed at 150 s) 5 |
| U-target | `AsyncCurrentValueTests/` | repair | 5 | passed 5 |

Per-invocation records (outcome, issue file:line, I07 progress markers): `logs/invocations.json`.

## Deviations

- None.

## Limits (fixed before results)

- The upstream test is a stress test: it races cancel() against update() 100,000 times. A parent failure shows the deadlock occurred within the time limit on this machine, not how often it occurs in an app.
- A deadlock is inferred from the time limit or the external timeout plus a stalled progress marker; no thread dump is taken.
- Debug build on one machine. No release build, no other scheduler conditions.
- Interpretation against PLAN.md is left to review.
