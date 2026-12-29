"""Check all P28 observations offline. No Swift commands are executed."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import re


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verify():
    base = Path(__file__).parent / "pilots/P28-Vapor-3536"
    read = lambda n: json.loads((base / n).read_bytes())
    rows, originals, plan = read("results.json")["invocations"], read("original-invocations.json"), read("schedule.json")["invocations"]
    logs = read("logs.json")
    for name, digest in read("hashes.json")["public_files"].items():
        check(hashlib.sha256((base / name).read_bytes()).hexdigest() == digest, name)
    check(len(rows) == len(originals) == len(plan) == len(logs) == 60, "Inventory")
    cases = ["I-target", "I-control", "W-target", "W-control", "S-upstream-success", "S-upstream-failure"]
    expected = Counter((c, r, a) for c in cases for r in ("parent", "repair") for a in range(1, 6))
    observed = Counter()
    previous = read("provenance.json")["frozen_before_first_invocation"]["frozen_utc"]
    changed = 0
    for row, original, planned in zip(rows, originals, plan):
        key, case, rev = row["id"], row["scenario"], row["revision"]
        check(all(row[k] == original[k] == v for k, v in planned.items()), key)
        check(row["original_outcome"] == original["outcome"], key)
        check(previous <= row["start_utc"] <= row["end_utc"], key)
        previous = row["end_utc"]
        observed[case, rev, row["attempt"]] += 1
        log = logs[key]
        check(hashlib.sha256(log.encode()).hexdigest() == row["log_sha256"], key)
        name = {"S-upstream-success": '"Concurrent waiters all receive the listening address"',
                "S-upstream-failure": '"Concurrent waiters all see a startup failure"'}.get(case, row["test"].split("/")[1])
        starts = log.count("Test " + name + " started.")
        issues = [s for s in log.splitlines() if "recorded an issue at" in s]
        if row["timed_out"]:
            check(case.startswith("S-") and rev == "parent" and not log and row["exit"] == -9
                  and row["seconds"] >= 150 and starts == 0, key)
            outcome = "timeout (test start unobserved)"
        else:
            check(starts == 1 and re.findall(r"Test run with (\d+) tests?", log) == ["1"], key)
            if case == "W-target" and rev == "parent":
                check(row["exit"] != 0 and len(issues) == 1 and "P28ServerProbes.swift:78:" in issues[0], key)
                outcome = "issues at P28ServerProbes.swift:78"
            else:
                check(not issues and row["exit"] == 0 and "Test " + name + " passed after" in log
                      and "Test run with 1 test in 1 suite passed" in log, key)
                outcome = "passed"
        markers = [s[4:] for s in log.splitlines() if s.startswith("P28 ")]
        check(markers == row["markers"] and row["outcome"] == outcome and row["tests_started"] == starts, key)
        if row["core"]:
            count = "1/4" if case == "W-target" and rev == "parent" else "4/4" if case == "W-target" else "1/1"
            check("sameInstanceOnSecondAccess=true" in markers and "resumed=" + count + " distinctPorts=1" in markers, key)
        if original["outcome"].startswith("selection problem"):
            check(case.startswith("S-") and rev == "repair" and outcome == "passed", key)
            changed += 1
    check(observed == expected and changed == 10, "Coverage")
    print("P28 verified 60 records, 10 corrected repair passes, 10 parent timeouts with no start evidence")


if __name__ == "__main__":
    verify()
