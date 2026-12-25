# swift-server/swift-service-lifecycle #177: cancelOnGracefulShutdown times out in one test and returns the wrong error in another (candidate I06)

The wrong error reproduced. The cancellation test timed out without test output. Outside the targeted sample and the 29-family denominator. Scouting candidate S06, theme c (TaskGroup cancellation).

## The case

[swift-server/swift-service-lifecycle #177](https://github.com/swift-server/swift-service-lifecycle/pull/177), "`cancelOnGracefulShutdown` hangs, if cancellation is not immediately", repair `d7fe0e731499a8dcce53bf4cbbc812c8e565d3a7`, first parent `3a186eae18cc7349cc33f5b67a08ad0826136561`, merged 2024-02-22. Fix author Fabian Fett. Neither report author had a role in it.

`cancelOnGracefulShutdown` runs the caller's operation and a shutdown watcher in a throwing task group. Reading the parent source suggests that the watcher can throw `CancellationError` first, so `group.next()` can surface that error before the operation finishes. The repair makes the watcher return a reason (`.cancelled` or `.gracefulShutdown`) and waits for the operation's own outcome.

## Result

Upstream tests added by the fix, `swift test --skip-build --filter`, 5 runs per revision, external timeout 120 s. Executed by hand by Ehsan Azish on 24 December 2026, Mac13,1 (M1 Max), macOS 27.3, Xcode 27.3, Swift 6.4.4 (`logs/environment.txt`).

| Test | Faulty parent `3a186eae` | Repair `d7fe0e73` | Upstream main `41bfb861` (2026-12-24) |
| --- | --- | --- | --- |
| `testCancelOnGracefulShutdownSurvivesCancellation` | **timed out 5/5** at the 120 s external limit | passed 5/5, 0.50–0.62 s | passed 5/5, 0.51–0.52 s |
| `testCancelOnGracefulShutdownSurvivesErrorThrown` | failed 5/5: the error thrown was not the operation's `MyError` (line 398), 4.9–5.7 s | passed 5/5, 0.50–0.53 s | passed 5/5, 0.51–0.52 s |

On main the tests are named `testCancelWhenGracefulShutdownSurvives*` (renamed by #181); the filter matches both names.

## Limits

- Faulty tree = parent sources unchanged + the repair's `GracefulShutdownTests.swift` (SHA-256 in `results.json`, equal to the upstream blob). The repair only appends the two tests and their test-local helpers, which use public API present on the parent.
- The cancellation invocations produced no test output before the external timeout. The logs cannot establish entry into the test body or where execution stopped. The second test, from the same build, ran and reported normally in every faulty run.
- At line 398 the cast to `MyError` failed. The assertion does not identify the caught error. The watcher's `CancellationError` is a possible explanation from the parent source.
- The test uses a deliberate 500 ms uncancellable delay. This is a constructed ordering, not a production rate.
- `first-run-no-tests/`: the first attempt used an XCTest filter with a `.` separator; macOS test IDs use `Class/test`, so no test ran in any of the 30 invocations. The runner recorded "no test ran", not a pass. The filter was corrected and the case rerun; only the rerun is evidence.

## Reproduce

`reproduction/scouting-batch1/runner/replay.py --root <scratch> --cases service-lifecycle-177` (see `../README.md`).
