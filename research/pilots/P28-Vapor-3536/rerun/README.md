# P28 independent rerun kit

For Pavel's second-operator rerun of P28 (Vapor #3536), as requested in the PR #7 review: same pinned revisions, inputs, invocation order and logs. Nothing is strengthened here; added registration or port checks belong in a separate probe and run.

## Run

From a checkout of the `research/feasibility-pilots` branch, on macOS with Xcode/Swift 6.4:

```
python3 research/pilots/P28-Vapor-3536/rerun/run_p28_rerun.py \
    --operator "Pavel Akhrameev (by hand)" \
    --scratch-parent /path/to/an/empty/scratch/folder
```

The scratch folder must exist and sit outside any repository. Expect two Vapor debug builds plus 60 invocations; the ten parent upstream rows each run to the 150 s bound. The packet and its zip land next to the run folder (`p28-rerun-<time>-review`).

## What is preserved, and checked first

Before anything is built, the runner checks these committed files against the original run's SHA-256 (from `provenance.json`) and stops on any mismatch:

| Input | Source in this folder |
| --- | --- |
| Probe `P28ServerProbes.swift` | as run on 25 December |
| Plan `PLAN.md`, including the superseded identity prediction | frozen plan |
| 60-row `schedule.json`, same IDs and order | frozen schedule |
| `Package.resolved` | the original run's date-capped resolution, used as-is on both trees |

Also unchanged: revisions `26a2dce4` / `e13d8b7f` (first parent verified), the repair's two test files on the parent, the same probe on both trees, SwiftPM debug, `--triple arm64-apple-macosx27.0`, one `swift test` process per row, Swift Testing only, 150 s bound, no retries. The runner also checks that every checked-out dependency revision equals the lockfile's pins.

## What differs from the original runner

- No mirror or re-resolution step: the original's resolution is reused, so both operators build identical dependency graphs.
- The console parser also counts Swift Testing display names as a started test, fixing the classification the PR #7 audit corrected. Outcome logic is otherwise identical, and raw logs are kept.
- `--scratch-parent` is required instead of defaulting to Ehsan's LaCie volume.

All three are listed in the packet's deviations.

## Comparing

The packet's `logs/invocations.json` uses the same row IDs as the original `results.json` in this folder, so the two runs compare row by row. Environment differences (machine, macOS, Xcode, Swift) are recorded in `run-meta.json`.
