"""Check the published pilot observations offline with Python 3.9+."""
import hashlib
import json
from collections import Counter
from pathlib import Path


def check(condition, label):
    if not condition:
        raise ValueError(label)


def verify(folder, p03):
    rows = json.loads((folder / "results.json").read_bytes())["invocations"]
    logs = json.loads((folder / "logs.json").read_bytes())
    cases = ["A-target", "A-control", "B-target", "B-control"]
    if not p03:
        cases.extend(["S-success", "S-intermediate"])
    expected = Counter((case, rev, i) for case in cases
                       for rev in ("parent", "repair") for i in range(1, 6))
    actual = Counter()
    methods = {}
    check({r["id"] for r in rows} == set(logs), "Log inventory")
    for index, row in enumerate(rows, 1):
        key = row["id"]
        case, rev, attempt = row["scenario"], row["revision"], row["attempt"]
        check(key == f"{index:02}-{case}-{rev}-{attempt}", key)
        actual[case, rev, attempt] += 1
        log = logs[key]
        check(hashlib.sha256(log.encode()).hexdigest() == row["log_sha256"], key)
        test = row["test"]
        check(methods.setdefault(case, test) == test, key)
        failing = rev == "parent" and case.endswith("-target")
        check((row["exit"] != 0) == failing, key)
        outcome = "passed"
        if p03:
            check(log.count("Test Case '") >= 1 and log.count("' started.") == 1, key)
            check("-[" + test.replace("/", " ") + "]' started." in log, key)
            if failing:
                outcome = "production assertion HTTPRequestStateMachine.swift:379"
                check(log.count("HTTPRequestStateMachine.swift:379: Assertion failed") == 1, key)
            else:
                check("Executed 1 test, with 0 failures" in log, key)
            prefix = "P03 "
            markers = [line[len(prefix):] for line in log.splitlines() if line.startswith(prefix)]
            if case.startswith("B"):
                check("response=413 pause=" + str(case == "B-target").lower() in markers, key)
                check((markers.index("callingFinish") == 3) == (case == "B-control"), key)
        else:
            suite, method = test.split("/")
            check(f"Suite {suite} started." in log and f"Test {method} started." in log, key)
            check(log.count("Test run with 1 test in 1 suite") == 1, key)
            check(log.count("recorded an issue at") == int(failing), key)
            if failing:
                outcome = ("TaskTests.swift:479" if case == "A-target"
                           else "ImagePipelineProgressiveDecodingTests.swift:330")
                check("recorded an issue at " + outcome + ":" in log and
                      "isCancelled → false" in log, key)
            else:
                check("Test run with 1 test in 1 suite passed" in log, key)
            markers = [line for line in log.splitlines() if line.startswith("P08 ")]
            check(markers == (["P08 queued=1 cancelled=false applied=0",
                               "P08 beforeFinalFailure applied=1",
                               "P08 finalDecodeFailed=true"] if case == "B-control" else []), key)
        check(row["outcome"] == outcome and row["markers"] == markers, key)
    check(actual == expected and len(set(methods.values())) == len(cases), folder.name)
    print(f"{folder.name} verified {len(rows)} records")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent / "pilots"
    verify(root / "P03-AsyncHTTPClient-934", True)
    verify(root / "P08-Nuke-898", False)
    from verify_p28 import verify as verify_p28
    verify_p28()
