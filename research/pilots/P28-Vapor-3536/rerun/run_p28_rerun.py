#!/usr/bin/env python3
"""P28 independent rerun: Vapor #3536. Second-operator replay of the original P28 run, unchanged in substance.

Run by hand in macOS Terminal, from a checkout of the research/feasibility-pilots branch:

    python3 research/pilots/P28-Vapor-3536/rerun/run_p28_rerun.py \
        --operator "Pavel Akhrameev (by hand)" --scratch-parent /path/to/an/empty/scratch/folder

Preserved from the original run (each checked by SHA-256 before anything is built):
  revisions, probe file, plan, the frozen 60-row schedule and its order, run configuration, the deployment
  triple (Amendment 1), and the exact dependency graph: the committed Package.resolved (the original run's
  date-capped resolution) is used as-is on both trees, so no mirror or re-resolution step runs.
Changed, and recorded in the packet: the console parser also recognises Swift Testing display names (the
  original parser missed them for the two upstream tests; outcome logic otherwise identical). Raw logs are kept.
Nothing is strengthened here: any added registration or port checks belong in a separate probe and run.
"""
import argparse, datetime as dt, hashlib, json, os, re, shutil, signal, socket, subprocess, sys, time, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent                      # research/pilots/P28-Vapor-3536
ORIGINAL = {                             # from PILOT/provenance.json of the original run
    "probe_sha256": "46976c01790d6aa3cc2bd169dc8268343a5492ee42c33daee8a53d96a8c4db26",
    "plan_sha256": "700c8a54d934b7bf5fa95bbf4a033923fdbff4354c2242473765e8b04d5a4cbf",
    "runner_sha256": "c3a21311b2d6b2d8126e45187f96f5542198d183776436cc5b73a291099695d0",
    "schedule_sha256": "1625ad62aa6b7691b4b19b716d6b439951b984de759f9ef2846ed4b5b68df0ff",
    "lockfile_sha256": "ceb0dfdbe6f3d03f6c3c38d1e4a0ee4b548af4ab36e8aa4794305b5b2abdc902",
    "run_started_utc": "2026-12-25T20:27:11.916+00:00",
    "operator": "Ehsan Azish (by hand)",
}
REPO_URL = "https://github.com/vapor/vapor.git"
ANCHOR = "vapor/vapor#3536"
PARENT = "26a2dce438a7c247bd9e45d0fcc9ddadc5465bf3"
REPAIR = "e13d8b7f48577e8bd7f434dafa3b1e8486b531a1"
PROBE = "Tests/VaporTests/P28ServerProbes.swift"
UPSTREAM_TESTS = ["Tests/VaporTests/ServerTLSTests.swift", "Tests/VaporTests/ClientTests.swift"]
EXPECTED_CHANGED = sorted([
    ".swift-version", "Sources/Vapor/HTTP/Server/NIOHTTPServerAdapter.swift", "Sources/Vapor/Server/Application+Servers.swift",
    "Sources/VaporTesting/TestingApplication.swift", "Sources/VaporTesting/TestingApplicationNew.swift",
    "Sources/VaporTesting/TestingApplicationTester.swift", "Sources/VaporTesting/withApp.swift",
    "Tests/VaporTests/ClientTests.swift", "Tests/VaporTests/ServerTLSTests.swift"])
METHODS = {
    "W-target": "P28ServerProbes/capturedFourWaiters()",
    "W-control": "P28ServerProbes/capturedOneWaiter()",
    "I-target": "P28ServerProbes/perAccessOneWaiterBeforePublication()",
    "I-control": "P28ServerProbes/perAccessOneWaiterAfterPublication()",
    "S-upstream-success": "ServerTLSTests/testConcurrentListeningAddressWaiters()",
    "S-upstream-failure": "ServerTLSTests/testConcurrentListeningAddressWaitersOnFailure()",
}
INPUT_FILES = ["PLAN.md", "P28ServerProbes.swift", "Package.resolved", "schedule.json"]
TIMEOUT = 150
# Amendment 1 (before any test ran): build both trees for macOS 27. See PLAN.md.
TRIPLE = "arm64-apple-macosx27.0"
PREVIOUS_STOPPED_RUN = "p28-vapor3536-20261225T181954Z (stopped at parent build; no tests ran)"


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(cmd, cwd=None, env=None, timeout=None, log=None):
    rec = {"command": [str(c) for c in cmd], "start_utc": utc()}
    t0 = time.monotonic()
    proc = subprocess.Popen([str(c) for c in cmd], cwd=cwd, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=timeout)
        rec["timed_out"] = False
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, _ = proc.communicate()
        rec["timed_out"] = True
    rec.update(end_utc=utc(), seconds=round(time.monotonic() - t0, 3), exit=proc.returncode)
    text = out.decode("utf-8", "replace")
    if log:
        Path(log).write_text(text)
    rec["output"] = text
    return rec


def stop(S, msg):
    (S / "STOPPED.txt").write_text(utc() + "\n" + msg + "\n")
    sys.exit("STOPPED: " + msg + "\nEverything so far is kept in " + str(S))


def must(rec, S, what):
    if rec["exit"] != 0 or rec["timed_out"]:
        stop(S, "%s failed (exit=%s timed_out=%s):\n%s" % (what, rec["exit"], rec["timed_out"], rec["output"][-3000:]))
    return rec["output"].strip()


def schedule():
    """Rank-derived order, as in the P03/P08 rule: alternate arm and revision order each round."""
    rank = hashlib.sha256(("swift-repairs-v01|family|" + ANCHOR).encode()).hexdigest()
    rows = []
    for i in range(5):
        arms, revs = ["W", "I"], ["parent", "repair"]
        if (int(rank[-2], 16) + i) % 2:
            arms.reverse()
        if (int(rank[-1], 16) + i) % 2:
            revs.reverse()
        for arm in arms:
            for role in ("target", "control"):
                for rev in revs:
                    rows.append((arm + "-" + role, rev, i + 1))
    for i in range(5):
        revs = ["parent", "repair"] if i % 2 == 0 else ["repair", "parent"]
        for case in ("S-upstream-success", "S-upstream-failure"):
            for rev in revs:
                rows.append((case, rev, i + 1))
    out = []
    for n, (case, rev, attempt) in enumerate(rows, 1):
        out.append({"id": "%02d-%s-%s-%d" % (n, case, rev, attempt), "scenario": case, "revision": rev,
                    "sha": PARENT if rev == "parent" else REPAIR, "attempt": attempt, "test": METHODS[case],
                    "filter": r"\." + re.escape(METHODS[case]), "timeout": TIMEOUT,
                    "core": not case.startswith("S-")})
    return {"family": ANCHOR, "rank": rank, "invocations": out}


def environment():
    env = {}
    for key, cmd in [("macos", ["sw_vers"]), ("arch", ["uname", "-m"]), ("cpu", ["sysctl", "-n", "machdep.cpu.brand_string"]),
                     ("hw_model", ["sysctl", "-n", "hw.model"]), ("mem_bytes", ["sysctl", "-n", "hw.memsize"]),
                     ("xcode", ["xcodebuild", "-version"]), ("macos_sdk_version", ["xcrun", "--sdk", "macosx", "--show-sdk-version"]),
                     ("swift", ["swift", "--version"]), ("swiftpm", ["swift", "package", "--version"]), ("git", ["git", "--version"])]:
        try:
            env[key] = " | ".join(l.strip() for l in run(cmd, timeout=120)["output"].strip().splitlines())
        except FileNotFoundError:
            env[key] = "not available"
    env["recorded_utc"] = utc()
    return env


def classify(out, rec, method):
    # Rerun parser fix: count any started test line (method name or "display name"), excluding "Test run".
    started = len([t for t in re.findall(r"Test (.+?) started\.", out) if t != "run"])
    runs = re.findall(r"Test run with (\d+) tests?", out)
    issues = [l.strip() for l in out.splitlines() if "recorded an issue" in l]
    issue_locs = re.findall(r"recorded an issue at ([A-Za-z0-9_+]+\.swift:\d+)", out)
    time_limit = [l.strip() for l in out.splitlines() if re.search(r"[Tt]ime limit", l)]
    crash = [l.strip() for l in out.splitlines() if re.search(r"Fatal error|Assertion failed|unexpected signal|signal code", l)]
    markers = [l.strip()[4:] for l in out.splitlines() if l.strip().startswith("P28 ")]
    passed = re.search(r"Test run with 1 test.* passed", out) is not None
    if rec["timed_out"]:
        outcome = "timeout (killed at %d s)" % TIMEOUT
    elif crash:
        outcome = "crash"
    elif started != 1 or runs != ["1"]:
        outcome = "selection problem (started=%d, run counts=%s)" % (started, runs)
    elif time_limit:
        outcome = "time limit exceeded"
    elif passed and rec["exit"] == 0 and not issues:
        outcome = "passed"
    elif issues:
        outcome = "issues at " + ", ".join(sorted(set(issue_locs))) if issue_locs else "issues recorded"
    else:
        outcome = "unclassified (see log)"
    return {"outcome": outcome, "tests_started": started, "test_run_counts": runs, "issue_lines": issues[:10],
            "time_limit_lines": time_limit[:5], "crash_lines": crash[:5], "markers": markers}


def sanitizer(S, R):
    home, user, host = str(Path.home()), os.environ.get("USER", ""), socket.gethostname().split(".")[0]
    subs = [(str(S.resolve()), "/SCRATCH"), (str(S), "/SCRATCH"), (str(R), "/REVIEW"), (home, "/HOME")]

    def clean(t):
        for a, b in subs:
            t = t.replace(a, b)
        t = re.sub(r"/(private/)?var/folders/[^/\s]+/[^/\s]+", "/VAR_FOLDERS", t)
        t = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "<email>", t)
        t = re.sub(r"\b[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}\b", "<uuid>", t)
        if len(user) > 2:
            t = re.sub(r"\b%s\b" % re.escape(user), "<user>", t)
        if len(host) > 2:
            t = t.replace(host, "<host>")
        return re.sub(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})", "<token>", t)
    return clean


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--operator", required=True)
    ap.add_argument("--scratch-parent", required=True, help="an existing folder outside any repository")
    ap.add_argument("--prepare-only", action="store_true")
    a = ap.parse_args()

    parent = Path(a.scratch_parent)
    if not parent.is_dir():
        sys.exit("%s does not exist." % parent)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    S, R = parent / ("p28-rerun-" + stamp), parent / ("p28-rerun-" + stamp + "-review")
    S.mkdir()
    R.mkdir()
    for d in ("raw", "raw/invocations", "tmp", "modules", "cache", "config", "security", "frozen-inputs"):
        (S / d).mkdir(parents=True, exist_ok=True)
    print("Run directory: ", S, "\nReview folder: ", R, flush=True)

    for f in INPUT_FILES:
        if not (PILOT / f).is_file():
            stop(S, "missing committed input " + f)
        shutil.copy2(PILOT / f, S / "frozen-inputs" / f)
    FI = S / "frozen-inputs"
    for f, key in (("P28ServerProbes.swift", "probe_sha256"), ("PLAN.md", "plan_sha256"),
                   ("schedule.json", "schedule_sha256"), ("Package.resolved", "lockfile_sha256")):
        if sha256(FI / f) != ORIGINAL[key]:
            stop(S, "%s does not match the original run (%s)" % (f, key))
    meta = {"pilot": "P28 Vapor #3536, independent rerun", "operator": a.operator, "rerun_of": ORIGINAL,
            "runner": "run_p28_rerun.py (derived from run_p28.py %s) written by Claude (AI assistant); executed by hand "
                      "by the operator" % ORIGINAL["runner_sha256"][:12],
            "started_utc": utc(), "input_sha256": {f: sha256(FI / f) for f in INPUT_FILES},
            "runner_sha256": sha256(Path(__file__)), "environment": environment(),
            "deviations": [], "ai_execution": False}
    json.dump(meta, open(S / "run-meta.json", "w"), indent=2)

    # Source, pair and exports.
    repo = S / "source.git"
    must(run(["git", "clone", "--bare", "--filter=blob:none", REPO_URL, repo], timeout=1800), S, "clone")
    for sha in (PARENT, REPAIR):
        if run(["git", "-C", repo, "cat-file", "-e", sha + "^{commit}"])["exit"] != 0:
            must(run(["git", "-C", repo, "fetch", "origin", sha], timeout=900), S, "fetch " + sha)
    fp = must(run(["git", "-C", repo, "rev-parse", REPAIR + "^1"]), S, "rev-parse")
    if fp != PARENT:
        stop(S, "repair first parent is %s, expected %s" % (fp, PARENT))
    changed = sorted(must(run(["git", "-C", repo, "diff", "--name-only", PARENT, REPAIR]), S, "diff").splitlines())
    if changed != EXPECTED_CHANGED:
        stop(S, "parent..repair changed files differ from the plan: %s" % changed)
    for rev, sha in (("parent", PARENT), ("repair", REPAIR)):
        (S / rev).mkdir()
        g = subprocess.Popen(["git", "-C", str(repo), "archive", sha], stdout=subprocess.PIPE)
        t = subprocess.run(["tar", "-x", "-C", str(S / rev)], stdin=g.stdout)
        g.stdout.close()
        if g.wait() != 0 or t.returncode != 0:
            stop(S, "git archive failed for " + rev)
        if (S / rev / "Package.resolved").exists():
            stop(S, rev + " export unexpectedly ships Package.resolved")
    # Parent gets only the repair's test files (the upstream test diff), both get the probe.
    for path in UPSTREAM_TESTS:
        data = subprocess.run(["git", "-C", str(repo), "show", REPAIR + ":" + path], stdout=subprocess.PIPE, check=True).stdout
        (S / "parent" / path).write_bytes(data)
    for rev in ("parent", "repair"):
        shutil.copy2(FI / "P28ServerProbes.swift", S / rev / PROBE)
    setup = {"first_parent_verified": PARENT, "changed_files": changed,
             "test_files_sha256": {p: {rev: sha256(S / rev / p) for rev in ("parent", "repair")} for p in UPSTREAM_TESTS + [PROBE]},
             "production_files_sha256": {p: {rev: sha256(S / rev / p) for rev in ("parent", "repair")}
                                         for p in EXPECTED_CHANGED if p.startswith("Sources/")},
             "package_swift_identical": sha256(S / "parent" / "Package.swift") == sha256(S / "repair" / "Package.swift"),
             "swift_version_file": {rev: (S / rev / ".swift-version").read_text().strip() for rev in ("parent", "repair")}}
    for p in UPSTREAM_TESTS + [PROBE]:
        if len(set(setup["test_files_sha256"][p].values())) != 1:
            stop(S, "test file differs between trees: " + p)
    for rev in ("parent", "repair"):
        for p in EXPECTED_CHANGED:
            if p.startswith("Sources/"):
                orig = subprocess.run(["git", "-C", str(repo), "show", (PARENT if rev == "parent" else REPAIR) + ":" + p],
                                      stdout=subprocess.PIPE, check=True).stdout
                if (S / rev / p).read_bytes() != orig:
                    stop(S, "production file altered in %s export: %s" % (rev, p))
    if not setup["package_swift_identical"]:
        stop(S, "Package.swift differs between parent and repair")
    meta["deviations"] += [
        "Independent rerun of the original P28 run (%s, %s). Revisions, probe, plan, schedule and order, configuration "
        "and the deployment triple %s are unchanged; each input was checked against the original's SHA-256." % (
            ORIGINAL["operator"], ORIGINAL["run_started_utc"], TRIPLE),
        "Dependencies: the original run's committed Package.resolved (its date-capped resolution, Amendment 2) is used "
        "as-is on both trees; no mirror or re-resolution step. Checked-out revisions must equal its pins.",
        "Parser: the console parser also recognises Swift Testing display names, which the original parser missed for "
        "the two upstream tests. Outcome logic is otherwise unchanged; raw logs are kept.",
        ".swift-version differs between trees (%s vs %s), as in the original run." % (
            setup["swift_version_file"]["parent"], setup["swift_version_file"]["repair"]),
    ]
    json.dump(setup, open(S / "raw" / "setup.json", "w"), indent=2)
    print("Exports ready; test files identical on both trees; production files untouched.", flush=True)
    if a.prepare_only:
        json.dump(meta, open(S / "run-meta.json", "w"), indent=2)
        print("--prepare-only: stopping before dependency resolution.")
        return

    # One dependency resolution, shared by both builds.
    env = dict(os.environ, TMPDIR=str(S / "tmp"), CLANG_MODULE_CACHE_PATH=str(S / "modules"),
               SWIFTPM_MODULECACHE_OVERRIDE=str(S / "modules"))
    common = lambda rev: ["--package-path", S / rev, "--scratch-path", S / ("build-" + rev), "--cache-path", S / "cache",
                          "--config-path", S / "config", "--security-path", S / "security", "--triple", TRIPLE]
    # Original run's resolution (date-capped, Amendment 2), used as-is: no mirrors, no re-resolution.
    for rev in ("parent", "repair"):
        shutil.copy2(FI / "Package.resolved", S / rev / "Package.resolved")
    builds = {}
    for rev in ("parent", "repair"):
        print("Building %s (debug, tests)..." % rev, flush=True)
        b = run(["swift", "build", "--build-tests", "-c", "debug", "--disable-automatic-resolution"] + common(rev),
                cwd=S, env=env, timeout=3600, log=S / "raw" / ("build-" + rev + ".log"))
        builds[rev] = {k: b[k] for k in ("command", "start_utc", "end_utc", "seconds", "exit", "timed_out")}
        json.dump(builds, open(S / "raw" / "builds.json", "w"), indent=2)
        if b["exit"] != 0 or b["timed_out"]:
            stop(S, "build of %s failed; see raw/build-%s.log. A fair pair cannot be built, so no tests were run." % (rev, rev))
    deps = {}
    for rev in ("parent", "repair"):
        state = json.loads((S / ("build-" + rev) / "workspace-state.json").read_text())
        deps[rev] = {d["packageRef"]["identity"]: d["state"].get("checkoutState", {}).get("revision")
                     for d in state["object"]["dependencies"]}
    if deps["parent"] != deps["repair"]:
        stop(S, "dependency revisions differ between builds")
    pins = {p["identity"]: p["state"]["revision"] for p in json.loads((FI / "Package.resolved").read_text())["pins"]}
    if deps["repair"] != pins:
        stop(S, "checked-out dependency revisions differ from the original run's Package.resolved")
    json.dump({"identical": True, "revisions": deps["repair"], "package_resolved_sha256": sha256(S / "repair" / "Package.resolved")},
              open(S / "raw" / "dependencies.json", "w"), indent=2)

    # Discover the six methods on both builds before any observation.
    for rev in ("parent", "repair"):
        r = run(["swift", "test", "list", "--skip-build", "--disable-xctest"] + common(rev), cwd=S, env=env, timeout=600,
                log=S / "raw" / ("list-" + rev + ".log"))
        missing = [m for m in METHODS.values() if m not in r["output"]]
        if missing:
            stop(S, "discovery on %s did not list: %s" % (rev, missing))

    sched = json.loads((FI / "schedule.json").read_text())
    if sched != schedule():
        stop(S, "committed schedule differs from the generator")
    shutil.copy2(FI / "schedule.json", S / "schedule.json")
    config = {"invocation": ["swift", "test", "--skip-build", "--disable-xctest", "<common args>", "--filter", "<row.filter>"],
              "timeout_seconds": TIMEOUT, "retries": 0, "one_process_per_row": True}
    (S / "run-config.json").write_text(json.dumps(config, indent=2) + "\n")
    meta["frozen_before_first_invocation"] = {"schedule_sha256": sha256(S / "schedule.json"),
                                              "config_sha256": sha256(S / "run-config.json"), "frozen_utc": utc()}
    json.dump(meta, open(S / "run-meta.json", "w"), indent=2)
    print("Schedule frozen. Running 60 invocations (40 core, 20 supplementary), one at a time.", flush=True)

    records = []
    rows = sched["invocations"]
    for n, row in enumerate(rows, 1):
        log = S / "raw" / "invocations" / (row["id"] + ".log")
        r = run(["swift", "test", "--skip-build", "--disable-xctest"] + common(row["revision"]) + ["--filter", row["filter"]],
                cwd=S, env=env, timeout=row["timeout"], log=log)
        rec = dict(row)
        rec.update({k: r[k] for k in ("command", "start_utc", "end_utc", "seconds", "exit", "timed_out")})
        rec.update(classify(r["output"], r, row["test"]))
        rec["log_sha256"] = sha256(log)
        records.append(rec)
        print("%2d/%d %-44s %s (%.1fs)" % (n, len(rows), row["id"], rec["outcome"], r["seconds"]), flush=True)
    (S / "raw" / "invocations.json").write_text(json.dumps(records, indent=2) + "\n")

    raw_hashes = {str(p.relative_to(S)): sha256(p) for p in sorted((S / "raw").rglob("*")) if p.is_file()}
    for f in ("run-meta.json", "schedule.json", "run-config.json"):
        raw_hashes[f] = sha256(S / f)
    (S / "RAW-SHA256.json").write_text(json.dumps(raw_hashes, indent=2) + "\n")
    meta.update(raw_records_hashed_utc=utc(), raw_manifest_sha256=sha256(S / "RAW-SHA256.json"), finished_utc=utc())
    json.dump(meta, open(S / "run-meta.json", "w"), indent=2)

    clean = sanitizer(S, R)
    shutil.copytree(FI, R / "frozen-inputs")
    lic = subprocess.run(["git", "-C", str(repo), "show", REPAIR + ":LICENSE"], stdout=subprocess.PIPE)
    if lic.returncode == 0:
        (R / "frozen-inputs" / "LICENSE-vapor.txt").write_bytes(lic.stdout)
    pairs = {}
    for p in sorted((S / "raw").rglob("*")):
        if p.is_file():
            dst = R / "logs" / p.relative_to(S / "raw")
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(clean(p.read_text(errors="replace")))
            pairs[str(p.relative_to(S / "raw"))] = {"raw_sha256": sha256(p), "sanitized_sha256": sha256(dst)}
    for f in ("run-meta.json", "schedule.json", "run-config.json"):
        (R / f).write_text(clean((S / f).read_text()))
        pairs[f] = {"raw_sha256": sha256(S / f), "sanitized_sha256": sha256(R / f)}
    (R / "SHA256-raw-and-sanitized.json").write_text(json.dumps(pairs, indent=2) + "\n")

    cells = {}
    for rec in records:
        cells.setdefault((rec["scenario"], rec["revision"]), []).append(rec["outcome"])
    table = ["| Scenario | Method | Revision | Attempts run | Outcomes |", "| --- | --- | --- | --- | --- |"]
    for (case, rev), outs in sorted(cells.items()):
        tally = {}
        for o in outs:
            tally[o] = tally.get(o, 0) + 1
        table.append("| %s | `%s` | %s | %d | %s |" % (case, METHODS[case], rev, len(outs), "; ".join("%s %d" % kv for kv in tally.items())))
    readme = ["# P28 independent rerun · Vapor #3536", "",
              "Operator: %s. Runner and probes written by Claude (AI assistant). This is an operator-executed run, not an "
              "AI-executed run, not an independent human classification and not author approval." % a.operator, "",
              "Parent `%s`, repair `%s` (first parent verified). Schedule frozen before the first invocation (SHA-256 in "
              "`run-meta.json`). One `swift test` process per row, Swift Testing only, %d s bound, no retries." % (PARENT, REPAIR, TIMEOUT),
              "", "## Counts per cell (observations only)", ""] + table + [
              "", "Per-invocation records (start/end, outcome, issue file:line, P28 markers): `logs/invocations.json`. "
              "Dependencies: the original run's Package.resolved on both builds, checked against the checkouts: `logs/dependencies.json`.", "",
              "## Deviations", ""] + ["- " + d for d in meta["deviations"]] + [
              "", "## Limits (fixed before results)", "",
              "- Ordering is constructed: probe waiters start first and get 300 ms to park before `run()`. A stranded waiter is "
              "detected by a 10 s deadline, not awaited. This shows what each repair obligation changes, not how often the order occurs.",
              "- Real loopback binds on 127.0.0.1 port 0 in a debug build. No production traffic, no release build.",
              "- The repair also changes VaporTesting's default host from `localhost` to `127.0.0.1`. All probes and both upstream tests "
              "set `127.0.0.1` explicitly, so that change is not exercised here.",
              "- The upstream tests are compound (identity and waiter storage together) and do not control order; they are supplementary.",
              "- Interpretation against PLAN.md is left to review.",
              "- Compare with the original run's results.json in research/pilots/P28-Vapor-3536/ row by row (same IDs, same order)."]
    (R / "README.md").write_text(clean("\n".join(readme) + "\n"))
    z = parent / (R.name + ".zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(R.rglob("*")):
            if p.is_file():
                zf.write(p, str(p.relative_to(parent)))
    print("\n" + "\n".join(table))
    print("\nRaw records (keep private): %s\nReview packet for Pavel:    %s\nZip:                        %s" % (S, R, z))


if __name__ == "__main__":
    main()
