# Approved report text for v1.2 (from scouting batch 1)

I05 and I06 are proposed illustrative cases outside the targeted sample and its 29-family denominator. Ehsan reports Pavel approved this revised wording by direct message. The text is promoted into `report/report-content.json` in PR #5, targeting `v1.2`; no submitted GitHub review or merge is claimed. The paragraphs below preserve the approved wording; the canonical report adds separate provenance and setup notes.

---

## I05. supabase-swift #1578: a stale subscribe attempt interferes with its replacement

While a subscribe attempt is suspended at an `await`, the `RealtimeChannel` actor can handle a reset or server close, cancel that attempt and start a replacement. On the parent (`ce2f5c89`), the old attempt can still send a join or clear state that belongs to its replacement. The replacement can also clear the shared flag that identifies a server close as the cause of cancellation. The repair (`79e5cd07`) tracks which task the server close cancelled, restricts cleanup to the task that owns the state, and checks cancellation after the awaited lookups before assigning `joinRef`. [SB1]

Two upstream tests pause the first access-token lookup. The parent writes `joinRef` before that lookup. The repair moves the lookup ahead of the cancellation check and the write. On the parent, both tests find that the replacement has lost its `.subscribing` state. In the server-close test the first caller also receives `CancellationError` instead of `channelClosedByServer`. The third test pauses the first connection attempt. After the reset and replacement attempt, the parent sends two `phx_join` messages and fails the reference and channel-state checks.

Each author ran each test five times per revision by hand. All three tests failed 5/5 at the same assertions on the parent and passed 5/5 on the repair. The first author used macOS 27.3 with Swift 6.4.4 and the second independently reran the tests on macOS 26.6.2 with Swift 6.4.2. Only the repair's test file was overlaid on the parent. The in-memory socket, test clock and explicit gates exercise selected orderings. They do not measure failure frequency in production.

As in I01, the actor can process other work during an `await`. Before publishing a result or clearing shared state, a resumed attempt must check whether it still owns that state.

## I06. swift-service-lifecycle #177: preserving the operation's outcome during cancellation

`cancelOnGracefulShutdown` runs the caller's operation and a shutdown watcher in a throwing task group. The parent source (`3a186eae`) shows how the watcher can throw `CancellationError` before the operation finishes. If the watcher finishes first, `group.next()` can surface its error. The repair (`d7fe0e73`) makes the watcher return a reason and waits for the operation's own result or error. [SL1]

The two upstream tests provide different evidence. For each author, all five parent invocations of the cancellation test reached the external 120-second limit without test output. The logs cannot establish whether the test body started or where execution stopped. In the separate error test, each author saw five failures in five parent runs at line 398. The caught error did not cast to the operation's `MyError`. The watcher's `CancellationError` is a possible explanation from the source. The assertion does not identify the actual error.

Both tests passed 5/5 per author on the repair and again on the later upstream revision `41bfb861`. The first author ran the tests by hand on macOS 27.3 with Swift 6.4.4. The second independently reran them by hand on macOS 26.6.2 with Swift 6.4.2. Only the repair's test file was overlaid on the parent. The tests deliberately delay the operation for 500 ms in an uncancellable task.

The watcher signals when to stop waiting for shutdown. The operation still owns the result or error that the caller should receive.

## Negative result (ledger only, not a report case)

supabase-swift #1428 (listener registration deferred to a `Task`): under the upstream test, only the precondition "registered synchronously" failed on the parent. The leak check (count 0 after cancellation) passed in 5 of 5 runs, so the described leak was not demonstrated. Recorded in `data/scouting-candidates.json`.

## References to add

**[SB1]** supabase-swift #1578, repair 79e5cd07af6af15296b2dd4400cd9eef00b442d5. https://github.com/supabase/supabase-swift/pull/1578

**[SL1]** swift-service-lifecycle #177, repair d7fe0e731499a8dcce53bf4cbbc812c8e565d3a7. https://github.com/swift-server/swift-service-lifecycle/pull/177

## Checklist rows that gain support

- "When is work obsolete? Revalidate after suspension points" → add illustrative I05.
- "Who owns completion?" → add illustrative I06.
