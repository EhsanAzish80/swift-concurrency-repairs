# I07 · Does Vexil #154's regression test deadlock the parent, and only because of the race?

**Prospective pilot plan, written 27 December 2026 before any I07 invocation.** Illustrative case for report v1.2, outside the 29-family sample and outside scouting (Vexil is below the 500-star scouting threshold). Prompted by a LinkedIn comment (Ahmed Saeed) on resuming continuations under a lock that a cancellation handler also takes. Runner and probes written by Claude at Ehsan Azish's request; the operator executes them by hand. The upstream diff and test were known during planning; no I07 outcome was.

## The repair

[unsignedapps/Vexil #154](https://github.com/unsignedapps/Vexil/pull/154), "Fix lock-order inversion deadlock in `AsyncCurrentValue`". Upstream committed the failing test first (`0e608b5394e0bcfe2a469c82fdc255cd964c7a6e`, "Added failing test to reproduce deadlock"), then the fix (`8a7dd58dfca8652bfd140edef03174985b42a03b`, "Moved resumption of pending continuations to outside the mutex"), merged without squashing. Only `Sources/Vexil/Utilities/AsyncCurrentValue.swift` differs.

On the parent, `update` resumes pending continuations inside `allocation.mutex.withLock` (in `wrappedValue`'s `didSet`). Resuming can take the runtime's task status lock. Cancellation takes that lock first and runs `onCancel`, which takes the mutex. Opposite lock order, so a deadlock is possible. The Swift standard library documents this hazard for `withTaskCancellationHandler`. The repair takes the continuations out under the lock and resumes them after.

## Scenarios

| Arm · role | Method | Expected parent | Expected repair |
| --- | --- | --- | --- |
| U target | upstream `AsyncCurrentValueTests` (100,000 iterations racing `cancel()` against `update()`, 1 min limit) | time limit or external timeout | passes |
| U control | `I07Probes/sequentialUpdateThenCancel` (same setup and count, update completes before `cancel()`) | passes | passes |
| P (supplementary) | `I07Probes/racingWithProgress` (upstream loop + `completed=N` every 5,000 iterations) | stalls before 100,000 | `finished=100000` |

## Pair, order and counting

- Parent is the upstream commit that added the test, so neither tree gets an overlay. Both trees get the same probe file. `Package.swift` and Vexil's shipped `Package.resolved` are identical on both, built with `--force-resolved-versions`; checked-out revisions must match the lockfile.
- Build each once in debug. Discover the three tests on both builds before any observation.
- 20 core rows (rank-derived alternation of role and revision order), then 10 supplementary rows. One `swift test` process per row, Swift Testing only, 150 s external bound, no retries, no replacement.
- Count a pass only when exactly one selected test started and passed with no issue. Time limit, timeout, crash and selection problems are separate outcomes.
- **Stable difference** = U target fails 5/5 on the parent and passes 5/5 on the repair, and U control passes 10/10. Fewer parent failures is reported as a rate on this machine, not as a non-reproduction of the mechanism.

## What this cannot show

How often the deadlock occurs in an app; release-build behaviour; a thread-level proof of the lock cycle (no thread dump is taken; the stall plus the time limit are the evidence).
