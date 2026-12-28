"""Offline check of sanitized I07 evidence. Never imports or runs the replay scripts."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent
PAIR = {"parent": "0e608b5394e0bcfe2a469c82fdc255cd964c7a6e",
        "repair": "8a7dd58dfca8652bfd140edef03174985b42a03b"}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(name, runner, script, size):
    p = ROOT / name
    meta = read(p / "run-meta.json")
    require(digest(ROOT / runner / script) == meta["runner_sha256"], script)
    for n, value in meta["input_sha256"].items():
        require(digest(ROOT / runner / "inputs" / n) == digest(p / "frozen-inputs" / n) == value, n)
    hashes = read(p / "SHA256-raw-and-sanitized.json")
    inventory = {str(f.relative_to(p / "logs")) for f in (p / "logs").rglob("*") if f.is_file()}
    require(set(hashes) == inventory | {"run-meta.json", "run-config.json", "schedule.json"}, name)
    for n, pair in hashes.items():
        file = p / n if n in ("run-meta.json", "run-config.json", "schedule.json") else p / "logs" / n
        require(digest(file) == pair["sanitized_sha256"], n)
    freeze = meta["frozen_before_first_invocation"]
    for n, key in (("schedule.json", "schedule_sha256"), ("run-config.json", "config_sha256")):
        require(digest(p / n) == freeze[key], n)
    records = read(p / "logs/invocations.json")
    plan = read(p / "schedule.json")["invocations"]
    require(len(records) == len(plan) == size, name)
    scenarios = ["U-target", "U-control", "P-progress"] if name == "main" else ["P-progress"]
    cells = Counter()
    previous = freeze["frozen_utc"]
    for r, expected in zip(records, plan):
        key = r["id"]
        require(all(r[k] == v for k, v in expected.items()) and r["sha"] == PAIR[r["revision"]], key)
        require(previous <= r["start_utc"] <= r["end_utc"], key)
        previous = r["end_utc"]
        log = p / "logs/invocations" / (key + ".log")
        require(r["log_sha256"] == hashes["invocations/" + key + ".log"]["raw_sha256"], key)
        text = log.read_text()
        starts = [v for v in re.findall(r"Test (.+?) started\.", text) if v != "run"]
        wanted = ('"AsyncCurrentValue does not deadlock when cancellation races a concurrent update"'
                  if r["scenario"] == "U-target" else r["test"].split("/")[1])
        if starts:
            require(starts == [wanted], key)
        require(r["command"][-2:] == ["--filter", expected["filter"]] and
                "--skip-build" in r["command"] and "--disable-xctest" in r["command"], key)
        markers = [v[4:] for v in text.splitlines() if v.startswith("I07 ")]
        require(starts == r["tests_started"] and markers == r["markers"], key)
        require(re.findall(r"Test run with (\d+) tests?", text) == r["test_run_counts"], key)
        if r["timed_out"]:
            require(not text and r["revision"] == "parent" and r["scenario"] != "U-control"
                    and r["seconds"] >= 150 and r["exit"] == -9 and
                    r["outcome"] == "timeout (killed at 150 s)", key)
        else:
            require(r["exit"] == 0 and r["outcome"] == "passed" and len(starts) == 1 and
                    "Test run with 1 test in 1 suite passed" in text and
                    "recorded an issue" not in text, key)
        if r["scenario"] == "U-control":
            require(markers[-1] == "finished=100000", key)
        if name == "progress":
            disk = (p / "logs/markers" / (key + ".txt")).read_text().splitlines()
            require(disk == r["file_markers"] and disk[0] == "started" and disk[-1] == r["last_file_marker"], key)
            require(disk[-1] in ("started", "completed=10") if r["revision"] == "parent"
                    else disk[-1] == "finished=100000", key)
        cells[r["scenario"], r["revision"], r["attempt"]] += 1
    require(cells == Counter((c, rev, a) for c in scenarios for rev in PAIR for a in range(1, 6)), name)
    require(previous <= meta["finished_utc"], name)
    setup, deps = read(p / "logs/setup.json"), read(p / "logs/dependencies.json")
    require(setup["changed_files"] == ["Sources/Vexil/Utilities/AsyncCurrentValue.swift"], name)
    require(setup["package_swift_identical"] and setup["package_resolved_identical"] and
            deps["identical"] and deps["matches_package_resolved"], name)
    require(digest(ROOT / "Package.resolved") == setup["package_resolved_sha256"] ==
            deps["package_resolved_sha256"], name)
    pins = read(ROOT / "Package.resolved")["pins"]
    require({v["identity"]: v["state"]["revision"] for v in pins} == deps["revisions"], name)
    verification = read(ROOT.parents[1] / "data/i07-verification.json")
    require(setup["production_file_sha256"]["parent"] == verification["source_hashes"]["parent_production"]
            and setup["production_file_sha256"]["repair"] == verification["source_hashes"]["repair_production"], name)
    for rev in PAIR:
        require(setup["test_files_sha256"]["Tests/VexilTests/Utilities/I07Probes.swift"][rev] ==
                meta["input_sha256"]["I07Probes.swift"], name)
        listing = (p / ("logs/list-" + rev + ".log")).read_text()
        require(listing.count("VexilTests.AsyncCurrentValueTests/") == 1, name)
    for build in read(p / "logs/builds.json").values():
        require(build["exit"] == 0 and not build["timed_out"], name)
    print(name + " verified " + str(size) + " invocations and all sanitized hashes")


if __name__ == "__main__":
    verify("main", "runner", "run_i07.py", 30)
    verify("progress", "runner-progress", "run_i07b.py", 10)
    rows = read(ROOT / "progress/logs/invocations.json")
    counts = Counter(r["last_file_marker"] for r in rows if r["revision"] == "parent")
    require(counts == {"completed=10": 4, "started": 1}, "Parent disk milestones")
    print("Verified parent milestones 4 at completed=10 and 1 at started. No Swift tests executed.")
