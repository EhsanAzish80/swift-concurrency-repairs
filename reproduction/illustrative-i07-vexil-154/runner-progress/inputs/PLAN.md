# I07 progress rerun (supplementary) · Vexil #154

**Written 28 December 2026, after the main I07 run and before this rerun.** The main run (`i07-vexil154-20261227T203839Z`) met the plan's stable-difference criterion: upstream test hung 5/5 on the parent and passed 5/5 on the repair; the sequential control passed 10/10. Its packet stays unchanged.

Two gaps remained, both because `swift test`'s buffered output is lost when a hung process is killed:
1. The parent logs are empty, so they cannot show that the hung process was inside the racing test.
2. The progress probe's stderr markers were lost the same way, so they cannot show how far the loop got.

**Change (test-side only):** probe v2 also appends each marker to a file named by `I07_MARKER_FILE`, opening and closing it per write so the data survives the kill. It records `started`, then `completed=N` after iterations 1, 10, 100 and every 1,000. Same pair, same lockfile, same build procedure, no production change.

**Run:** only the 10 `racingWithProgress` rows, alternating revision order, 150 s bound, no retries. The runner reads each marker file after the process ends.

**Expected:** parent rows hang, with `started` on disk and a last `completed=N` below 100,000; repair rows reach `finished=100000`. If a parent row finishes, it is reported as found.

**What this adds and does not:** where each hung run stopped and proof it was in the test. Not a thread dump, not a rate outside this machine.
