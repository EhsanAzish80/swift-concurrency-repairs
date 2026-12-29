# Swift concurrency research pilots

These three feasibility pilots ask what a failing regression test actually establishes. Both families already appear in the [report](../report/report.md). They stay outside the planned study sample. Repetitions measure consistency on one machine. They do not increase the family count or establish agreement between reviewers.

| Pilot | Question | Evidence |
|---|---|---|
| [P03 · AsyncHTTPClient #934](pilots/P03-AsyncHTTPClient-934/) | Does event order matter when the status stays at 413? | 40 XCTest calls |
| [P08 · Nuke #898](pilots/P08-Nuke-898/) | Does a missing cancellation flag establish that a processor ran? | 40 core and 20 supplementary Swift Testing calls |

| [P28 · Vapor #3536](pilots/P28-Vapor-3536/) | Which waiters resumed within the observation window? | 40 core and 20 supplementary calls |

## How to review

Read each test and its control before comparing the parent and repair. Each results.json lists the exact Git revisions and the ordered invocations. Match the ID to the corresponding sanitized test output in logs.json. The SHA-256 in each row covers the decoded UTF-8 log, including its final newline.

Run `python3 -B research/verify.py` from the repository root to check the stored logs, test selections, outcomes and repetitions without building Swift. The repository manifest also covers the pilot files. This public subset omits the private workspaces, build logs and original review packets.

## Execution and scope

On 25 December 2026 Ehsan Azish launched the three automated runners on one Apple M1 Max running macOS 27.3, Xcode 27.3 and Swift 6.4.4. Each revision had its own SwiftPM debug build. Each selected method ran in a separate process five times per revision. No invocation was replaced. Claude wrote the P03 and P28 runners. Codex prepared the test inputs and controls, wrote the P08 runner, checked the records and helped draft these notes.

The interpretations are proposals for review. None of the pilots has an independent second-operator run in this submission. This material leaves the report, release metadata and 29-family ledger unchanged.

P28 corrects ten repair outcomes from saved logs. The ten parent upstream timeouts have empty logs. See the P28 note for the unverified registration order and the parent provider’s existing adapter cache.
