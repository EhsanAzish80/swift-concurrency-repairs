# P28 · What does Vapor #3536 repair, and what do its tests establish?

**Prospective pilot plan, written 25 December 2026 before any P28 invocation.** Family P28 from the 29-family ledger (cohort A, primary obligation: exclusive ownership). Development example only: excluded from any fresh evaluation sample and from estimates of human agreement. Runner and probes written by Claude at Ehsan Azish's request; the operator executes them by hand. The upstream diff was known during planning; no P28 test outcome was.

## The repair

[Vapor #3536](https://github.com/vapor/vapor/pull/3536) "Fix Tests Hanging", repair `e13d8b7f48577e8bd7f434dafa3b1e8486b531a1`, first parent `26a2dce438a7c247bd9e45d0fcc9ddadc5465bf3`. Two production obligations in one patch:

1. **Server identity.** On the parent, `Application.server` calls the factory on every access, so `app.server.run()` and `app.server.listeningAddress` reach different `NIOHTTPServerAdapter` instances. The repair caches one instance.
2. **Waiter storage.** On the parent, each adapter keeps a single `CheckedContinuation` slot for `listeningAddress`; a second waiter overwrites the first. The repair keeps an array and resumes every waiter, on success and on startup failure.

The parent's `listeningAddress` first reads an application-wide `sharedAddress`. So a waiter on the wrong instance is stranded only if it parks *before* the address is published. Both defects are order-dependent.

The patch also changes VaporTesting's default host from `localhost` to `127.0.0.1`, raises some test deadlines, and bumps `.swift-version`. None of that is under test here: every probe and both upstream tests bind `127.0.0.1` explicitly.

## Scenarios

Two factors, varied one at a time: **instance** (`captured`: one `app.server` value for run and every waiter; `perAccess`: `app.server` read again each time, as the upstream test does) and **waiters** (1 or 4). Probe ordering is constructed: waiters start, get 300 ms to park, then `run()` starts. Each probe counts resumed waiters until a 10 s deadline and never awaits a stranded one.

| Arm · role | Method | Change against its control | Expected parent | Expected repair |
| --- | --- | --- | --- | --- |
| W target | `capturedFourWaiters` | 4 waiters instead of 1, same instance | fewer than 4 resumed | 4 resumed |
| W control | `capturedOneWaiter` | — | 1 resumed | 1 resumed |
| I target | `perAccessOneWaiterBeforePublication` | separate instances, waiter parks before publication | 0 resumed | 1 resumed |
| I control | `perAccessOneWaiterAfterPublication` | separate instances, waiter asks after publication | 1 resumed (via `sharedAddress`) | 1 resumed |
| S | upstream `testConcurrentListeningAddressWaiters` | compound, order not controlled | not predicted | passes |
| S | upstream `testConcurrentListeningAddressWaitersOnFailure` | compound, startup failure path | not predicted | passes |

Every probe also prints `sameInstanceOnSecondAccess` (expected false on the parent, true on the repair) and `resumed=k/N`.

## Pair, order and counting

- Export both revisions with `git archive`. Production files byte-identical to upstream on both. Parent receives only the repair's two changed test files; both receive the same probe file. `Package.swift` is identical on both.
- Resolve dependencies once, copy that `Package.resolved` to both, build each once in debug with `--disable-automatic-resolution`, and require identical dependency revisions.
- Discover all six method IDs on both builds before any observation.
- 40 core rows in a rank-derived order (alternating arm and revision order each round, as in the P03/P08 rule for this family's anchor), then 20 supplementary rows. One `swift test` process per row, Swift Testing only, 150 s bound, no retries, no replacement.
- Count a pass only when exactly one selected test started and the run reports it passed with no issue. A timeout, time-limit failure, crash or selection problem is its own outcome.
- **A stable difference for an arm** = target differs between revisions in 5/5 on each side, its control passes 10/10, and the `resumed` markers match the expectation above. Otherwise the arm is inconclusive. Report all rows regardless.

## What this cannot show

How often the stranding order occurs in real deployments; release-build behaviour; anything about the `localhost` change; whether the two obligations ever occur separately in production.

## Amendment 1 (25 December 2026, before any test invocation)

The first attempt (`p28-vapor3536-20261225T181954Z`) stopped at the parent build, as the plan requires, and ran no tests. The failure was in a dependency, not in Vapor or the probes: `swift-async-algorithms` 1.1.5, the newest release on the repair date, compiles its `AsyncStreaming` module against standard-library container types that the macOS 27.3 SDK marks available from macOS 27, while building for macOS 12. Upstream pinned a Swift 6.4 snapshot toolchain at the time; on a release toolchain neither tree builds.

Change: both trees are built, listed and tested with `--triple arm64-apple-macosx27.0` (deployment target macOS 27). Same flag on both, no source change, dependency resolution unchanged. The deployment target affects availability checking only; the tests run on macOS 27.3 either way. Everything else in this plan is unchanged.

## Amendment 2 (25 December 2026, before any test invocation)

The second attempt (`p28-vapor3536-20261225T192935Z`) also stopped at the parent build and ran no tests. With Amendment 1 the availability errors were gone; the remaining error was `value of type 'UniqueDeque<Element>?' has no member 'borrow'` in `swift-async-algorithms` 1.1.5. Vapor ships no lockfile, so resolving in December picked `swift-collections` 1.7.8, which no longer provides `Optional.borrow()`. `swift-collections` 1.6.0, the newest release on the repair date, still has it.

Change: dependencies are resolved as they stood on the repair commit's committer date. Each dependency is bare-cloned into the run directory, tags created after that date are deleted from the local clone, and SwiftPM is pointed at those clones with `config set-mirror`. The run records both today's unrestricted resolution and the date-capped one, with the number of tags removed per dependency (`dependency-resolution.json`). One resolution is still shared by both trees and must produce identical checkouts. Amendment 1 stays in force. Nothing else changes.

## Probe correction (25 December 2026, before any test invocation)

With Amendment 2 the third attempt (`p28-vapor3536-20261225T195401Z`) built every dependency and stopped compiling the probe file: `run()` is not visible without `import ServiceLifecycle` (Vapor enables `MemberImportVisibility`). The probe gains that one import line. No test logic, scenario or expectation changes. No test has run.
