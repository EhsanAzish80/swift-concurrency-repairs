# supabase/supabase-swift #1578: a stale subscribe resumes into its replacement's state (candidate I05)

Status: reproduced. Outside the targeted sample and the 29-family denominator. Scouting candidate S02, theme d (actor reentrancy / post-await state).

## The case

[supabase/supabase-swift #1578](https://github.com/supabase/supabase-swift/pull/1578), repair `79e5cd07af6af15296b2dd4400cd9eef00b442d5`, first parent `ce2f5c89b724f2f96ccd316c6517c59b29a5e693`, merged 2026-10-20. Fix author Ranbir Singh (@AndroidPoet), co-authored by Guilherme Souza. Neither report author had a role in it.

`RealtimeChannel` is an actor. A reset or server close can cancel a suspended subscribe attempt while a replacement starts. On the parent, a stale attempt can send an extra join or clear the replacement's state. The new attempt can also clear a shared server-close flag, leaving the old caller with `CancellationError` instead of `channelClosedByServer`. The repair associates a server close with the cancelled task, limits cleanup to the owner of the current state, and checks cancellation after the awaited lookups before writing `joinRef`.

Actor isolation allows other work during suspension. A resumed attempt needs to check whether it still owns the channel state.

## Result

Upstream tests added by the fix, run with `swift test --skip-build --filter <name>`, 5 runs per revision. Executed by hand by Ehsan Azish on 24 December 2026, Mac13,1 (M1 Max), macOS 27.3, Xcode 27.3, Swift 6.4.4 (`logs/environment.txt`).

| Test | Faulty parent `ce2f5c89` | Repair `79e5cd07` |
| --- | --- | --- |
| `staleSubscribeFailureLeavesReplacementSubscribeUntouched` | failed 5/5: channel no longer `.subscribing` (line 285) | passed 5/5 |
| `serverCloseDuringStaleSubscribeStillSurfacesTypedError` | failed 5/5: `CancellationError` instead of `RealtimeError`; kind not `channelClosedByServer`; channel no longer `.subscribing` (lines 315, 316, 318) | passed 5/5 |
| `cancelledStaleSubscribeNeverJoinsAfterReconnect` | failed 5/5: two `phx_join` messages sent, `joinRef` differs from the observed join reference and the channel is no longer `.subscribing` (lines 355, 356, 357) | passed 5/5 |

Every faulty run failed at the same expectations. Test bodies took 0.015–0.03 s; the 5 s wall time per run is test-binary launch.

## Limits

- Faulty tree = parent sources unchanged + the repair's `RealtimeChannelSubscriptionTests.swift` (SHA-256 recorded in `results.json`, equal to the upstream blob). That is the only file under `Tests/RealtimeTests` that differs between parent and repair; its new `Gate` and harness hooks use the `accessToken` option and `wsTransport` closure that already exist on the parent.
- The first two tests pause the initial access-token lookup. The parent performs it inside `performJoin` after assigning `joinRef`. The repair performs it before the cancellation check and the assignment.
- The third test pauses the first connection attempt, starts a replacement after a reset, then releases the gate. The in-memory socket and test clock exercise selected orderings. These counts do not measure production frequency.
- Upstream `Package.resolved` was out of date at both revisions, so the pinned build was refused and SwiftPM resolved dependencies fresh. Both revisions resolved to identical dependency versions (`logs/*-build.log`).
- Not run on upstream main: the three test names do not exist on main `f8dc2936` (2026-12-24).

## Reproduce

`reproduction/scouting-batch1/runner/replay.py --root <scratch> --cases supabase-1578` (see `../README.md`).
