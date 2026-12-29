# P08 · What does a missing cancellation flag establish?

[Nuke #898](https://github.com/kean/Nuke/pull/898) · [Results](results.json) · [Sanitized logs](logs.json)

| Scenario | Parent 65d0a5ea | Repair 0fb3c57b |
|---|---|---|
| A · dependency fails | Flag check at 479 failed 5/5 | Passed 5/5 |
| A control · task reports its own failure | Passed 5/5 | Passed 5/5 |
| B · final failure while preview queued | Flag check at 330 failed 5/5 | Passed 5/5 |
| B control · release preview before failure | Passed 5/5 | Passed 5/5 |
| Supplementary · success | Passed 5/5 | Passed 5/5 |
| Supplementary · intermediate value | Passed 5/5 | Passed 5/5 |

A checks the flag on a standalone operation. B holds a preview on a suspended queue and delivers the remaining chunks. The [upstream test](https://github.com/kean/Nuke/blob/0fb3c57b0dad08a4b71329f06e16a6e8a195f0f7/Tests/NukeTests/ImagePipelineTests/ImagePipelineProgressiveDecodingTests.swift#L297-L335) accepts an ImagePipeline.Error at 325 and checks the first operation at 330. Each parent failure recorded a false flag.

Line 330 is a nonfatal expectation. The test resumes the queue, waits for it to drain and checks for zero processor calls at 333 and no cached value for this request at 334. None of the ten completed B target runs reported an issue at either later check. The target logs contain no separate counter or cache readings.

Compare IDs 01–04. The [positive control](P08QueueControl.swift) released the preview before the final failure. All ten controls recorded one queued operation with zero applications, then one processor call, then the injected decoder failure. The control also builds the pipeline directly and checks a narrower error, limiting attribution to timing alone.

**Proposed interpretation.** Both targets directly establish a cancellation-state difference. The flag is only a proxy for processor activity. These runs show no excess processor calls after failure. They cannot establish closure execution, memory retention, stale display or the separate effect of the disposal guard changed in the same repair.

## Replay context

Use the pinned revisions in results.json. Apply [the upstream tests](upstream-tests.patch) to the parent. On both trees apply the [SwiftPM test adapter](test-adapter.patch) and place P08QueueControl.swift under Tests. The adapter adds a test target, uses Bundle.module and adjusts three helper conformances. Both upstream test files match the repair. Build each tree once in debug mode with six jobs. Select each recorded method separately using Swift Testing with XCTest disabled and a 600-second ceiling. Check that exactly one intended method ran. The final 20 calls are supplementary. See the upstream [license](LICENSE).
