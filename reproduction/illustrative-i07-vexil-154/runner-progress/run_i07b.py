#!/usr/bin/env python3
"""I07 progress rerun (supplementary): Vexil #154 (continuation resumed inside a mutex that a cancellation handler also takes). Operator-executed.

Run by hand in macOS Terminal:

    python3 run_i07b.py --operator "Ehsan Azish (by hand)"

Python 3 standard library only. Needs git, tar and Xcode / Swift.

Design (fixed before any run; see PLAN.md):
  Arm U   target  upstream AsyncCurrentValueTests (100,000 racing iterations, 1 min limit)
          control I07Probes/sequentialUpdateThenCancel (same setup, update finishes before cancel)
  Supplementary P  I07Probes/racingWithProgress (upstream loop + progress marker every 5,000 iterations)
One `swift test` process per row, Swift Testing only, 5 per revision, 150 s bound, no retries. 30 rows.
Both trees use Vexil's own Package.resolved (identical on both). No overlays: the failing test was committed
upstream before the fix, so the parent already contains it.
"""
import argparse, datetime as dt, hashlib, json, os, re, shutil, signal, socket, subprocess, sys, time, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "inputs"
SCRATCH_PARENT = Path("/Volumes/Lacie/AI-Scratch/codex")
REPO_URL = "https://github.com/unsignedapps/Vexil.git"
ANCHOR = "unsignedapps/Vexil#154"
PARENT = "0e608b5394e0bcfe2a469c82fdc255cd964c7a6e"
REPAIR = "8a7dd58dfca8652bfd140edef03174985b42a03b"
PROBE = "Tests/VexilTests/Utilities/I07Probes.swift"
UPSTREAM_TEST = "Tests/VexilTests/Utilities/AsyncCurrentValueTests.swift"
PROD = "Sources/Vexil/Utilities/AsyncCurrentValue.swift"
EXPECTED_CHANGED = [PROD]
METHODS = {
    "U-target": "AsyncCurrentValueTests/",
    "U-control": "I07Probes/sequentialUpdateThenCancel()",
    "P-progress": "I07Probes/racingWithProgress()",
}
INPUT_FILES = ["PLAN.md", "I07Probes.swift"]
TIMEOUT = 150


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
    """Rank-derived order: alternate role and revision order each round; supplementary rows last."""
    rank = hashlib.sha256(("swift-repairs-v01|family|" + ANCHOR).encode()).hexdigest()
    rows = []
    for i in range(5):
        for rev in (["parent", "repair"] if i % 2 == 0 else ["repair", "parent"]):
            rows.append(("P-progress", rev, i + 1))
    out = []
    for n, (case, rev, attempt) in enumerate(rows, 1):
        out.append({"id": "%02d-%s-%s-%d" % (n, case, rev, attempt), "scenario": case, "revision": rev,
                    "sha": PARENT if rev == "parent" else REPAIR, "attempt": attempt, "test": METHODS[case],
                    "filter": r"\." + re.escape(METHODS[case]), "timeout": TIMEOUT, "core": False})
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
    started = [t for t in re.findall(r"Test (.+?) started\.", out) if t != "run"]
    runs = re.findall(r"Test run with (\d+) tests?", out)
    issues = [l.strip() for l in out.splitlines() if "recorded an issue" in l]
    issue_locs = re.findall(r"recorded an issue at ([A-Za-z0-9_+]+\.swift:\d+)", out)
    time_limit = [l.strip() for l in out.splitlines() if re.search(r"[Tt]ime limit", l)]
    crash = [l.strip() for l in out.splitlines() if re.search(r"Fatal error|Assertion failed|unexpected signal|signal code", l)]
    markers = [l.strip()[4:] for l in out.splitlines() if l.strip().startswith("I07 ")]
    passed = re.search(r"Test run with 1 test.* passed", out) is not None
    if rec["timed_out"]:
        outcome = "timeout (killed at %d s)" % TIMEOUT
    elif crash:
        outcome = "crash"
    elif len(started) != 1 or (runs and runs != ["1"]):
        outcome = "selection problem (started=%d, run counts=%s)" % (len(started), runs)
    elif time_limit:
        outcome = "time limit exceeded"
    elif passed and rec["exit"] == 0 and not issues:
        outcome = "passed"
    elif issues:
        outcome = "issues at " + ", ".join(sorted(set(issue_locs))) if issue_locs else "issues recorded"
    else:
        outcome = "unclassified (see log)"
    last = [m for m in markers if m.startswith("completed=") or m.startswith("finished=")]
    return {"outcome": outcome, "tests_started": started, "test_run_counts": runs, "issue_lines": issues[:10],
            "time_limit_lines": time_limit[:5], "crash_lines": crash[:5], "markers": markers,
            "last_progress_marker": last[-1] if last else None}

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
    ap.add_argument("--scratch-parent", default=str(SCRATCH_PARENT))
    ap.add_argument("--prepare-only", action="store_true")
    a = ap.parse_args()

    parent = Path(a.scratch_parent)
    if not parent.is_dir():
        sys.exit("%s is not available. Is the LaCie volume mounted? Not falling back to another disk." % parent)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    S, R = parent / ("i07b-vexil154-progress-" + stamp), parent / ("i07b-vexil154-progress-" + stamp + "-review-for-pavel")
    S.mkdir()
    R.mkdir()
    for d in ("raw", "raw/invocations", "tmp", "modules", "cache", "config", "security", "frozen-inputs"):
        (S / d).mkdir(parents=True, exist_ok=True)
    print("Run directory: ", S, "\nReview folder: ", R, flush=True)

    for f in INPUT_FILES:
        if not (INPUTS / f).is_file():
            stop(S, "missing input " + f)
        shutil.copy2(INPUTS / f, S / "frozen-inputs" / f)
    FI = S / "frozen-inputs"
    meta = {"pilot": "I07 Vexil #154, progress rerun (supplementary)", "operator": a.operator,
            "runner": "run_i07b.py and probes (v2) written by Claude (AI assistant); executed by hand by the operator",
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
        if not (S / rev / "Package.resolved").exists():
            stop(S, rev + " export does not ship Package.resolved")
    # No overlays: the failing test is already on the parent. Both trees get the same probe file.
    for rev in ("parent", "repair"):
        shutil.copy2(FI / "I07Probes.swift", S / rev / PROBE)
    setup = {"first_parent_verified": PARENT, "changed_files": changed,
             "test_files_sha256": {p: {rev: sha256(S / rev / p) for rev in ("parent", "repair")} for p in [UPSTREAM_TEST, PROBE]},
             "production_file_sha256": {rev: sha256(S / rev / PROD) for rev in ("parent", "repair")},
             "package_swift_identical": sha256(S / "parent" / "Package.swift") == sha256(S / "repair" / "Package.swift"),
             "package_resolved_identical": sha256(S / "parent" / "Package.resolved") == sha256(S / "repair" / "Package.resolved"),
             "package_resolved_sha256": sha256(S / "repair" / "Package.resolved")}
    for p in [UPSTREAM_TEST, PROBE]:
        if len(set(setup["test_files_sha256"][p].values())) != 1:
            stop(S, "test file differs between trees: " + p)
    if not (setup["package_swift_identical"] and setup["package_resolved_identical"]):
        stop(S, "Package.swift or Package.resolved differs between parent and repair")
    json.dump(setup, open(S / "raw" / "setup.json", "w"), indent=2)
    print("Exports ready; test files identical on both trees; production files untouched.", flush=True)
    if a.prepare_only:
        json.dump(meta, open(S / "run-meta.json", "w"), indent=2)
        print("--prepare-only: stopping before dependency resolution.")
        return

    # Vexil's own lockfile, used as shipped on both trees.
    env = dict(os.environ, TMPDIR=str(S / "tmp"), CLANG_MODULE_CACHE_PATH=str(S / "modules"),
               SWIFTPM_MODULECACHE_OVERRIDE=str(S / "modules"))
    common = lambda rev: ["--package-path", S / rev, "--scratch-path", S / ("build-" + rev), "--cache-path", S / "cache",
                          "--config-path", S / "config", "--security-path", S / "security"]
    builds = {}
    for rev in ("parent", "repair"):
        print("Building %s (debug, tests)..." % rev, flush=True)
        b = run(["swift", "build", "--build-tests", "-c", "debug", "--force-resolved-versions"] + common(rev),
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
    pins = {p["identity"]: p["state"]["revision"] for p in json.loads((S / "repair" / "Package.resolved").read_text())["pins"]}
    mismatch = {k: (v, pins.get(k)) for k, v in deps["repair"].items() if pins.get(k) != v}
    if mismatch:
        stop(S, "checked-out dependency revisions differ from Package.resolved: %s" % mismatch)
    json.dump({"identical": True, "matches_package_resolved": True, "revisions": deps["repair"],
               "package_resolved_sha256": sha256(S / "repair" / "Package.resolved")},
              open(S / "raw" / "dependencies.json", "w"), indent=2)

    # Discover the six methods on both builds before any observation.
    for rev in ("parent", "repair"):
        r = run(["swift", "test", "list", "--skip-build", "--disable-xctest"] + common(rev), cwd=S, env=env, timeout=600,
                log=S / "raw" / ("list-" + rev + ".log"))
        missing = [m for m in METHODS.values() if m not in r["output"]]
        if missing:
            stop(S, "discovery on %s did not list: %s" % (rev, missing))

    sched = schedule()
    (S / "schedule.json").write_text(json.dumps(sched, indent=2) + "\n")
    config = {"invocation": ["swift", "test", "--skip-build", "--disable-xctest", "<common args>", "--filter", "<row.filter>"],
              "timeout_seconds": TIMEOUT, "retries": 0, "one_process_per_row": True}
    (S / "run-config.json").write_text(json.dumps(config, indent=2) + "\n")
    meta["frozen_before_first_invocation"] = {"schedule_sha256": sha256(S / "schedule.json"),
                                              "config_sha256": sha256(S / "run-config.json"), "frozen_utc": utc()}
    json.dump(meta, open(S / "run-meta.json", "w"), indent=2)
    print("Schedule frozen. Running 10 progress invocations, one at a time.", flush=True)

    records = []
    rows = sched["invocations"]
    for n, row in enumerate(rows, 1):
        log = S / "raw" / "invocations" / (row["id"] + ".log")
        (S / "raw" / "markers").mkdir(exist_ok=True)
        marker_file = S / "raw" / "markers" / (row["id"] + ".txt")
        row_env = dict(env, I07_MARKER_FILE=str(marker_file))
        r = run(["swift", "test", "--skip-build", "--disable-xctest"] + common(row["revision"]) + ["--filter", row["filter"]],
                cwd=S, env=row_env, timeout=row["timeout"], log=log)
        rec = dict(row)
        file_markers = marker_file.read_text().split() if marker_file.exists() else []
        rec["file_markers"] = file_markers
        rec["started_marker_on_disk"] = "started" in file_markers
        rec["last_file_marker"] = file_markers[-1] if file_markers else None
        rec.update({k: r[k] for k in ("command", "start_utc", "end_utc", "seconds", "exit", "timed_out")})
        rec.update(classify(r["output"], r, row["test"]))
        rec["log_sha256"] = sha256(log)
        records.append(rec)
        print("%2d/%d %-34s %s (%.1fs) last marker on disk: %s" % (n, len(rows), row["id"], rec["outcome"], r["seconds"],
                                                                   rec["last_file_marker"]), flush=True)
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
        (R / "frozen-inputs" / "LICENSE-vexil.txt").write_bytes(lic.stdout)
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
    table = ["| Scenario | Method | Revision | Attempts run | Outcomes | Last marker on disk, per attempt |", "| --- | --- | --- | --- | --- | --- |"]
    lastm = {}
    for rec in records:
        lastm.setdefault((rec["scenario"], rec["revision"]), []).append(rec["last_file_marker"] or "none")
    for (case, rev), outs in sorted(cells.items()):
        tally = {}
        for o in outs:
            tally[o] = tally.get(o, 0) + 1
        table.append("| %s | `%s` | %s | %d | %s | %s |" % (case, METHODS[case], rev, len(outs), "; ".join("%s %d" % kv for kv in tally.items()),
                                                    ", ".join(lastm[(case, rev)])))
    readme = ["# I07 progress rerun (supplementary) · Vexil #154", "",
              "Operator: %s. Runner and probes written by Claude (AI assistant). This is an operator-executed run, not an "
              "AI-executed run, not an independent human classification and not author approval." % a.operator, "",
              "Parent `%s` (upstream commit that added the failing test), repair `%s` (first parent verified). Only `%s` "
              "differs. Vexil's own Package.resolved on both trees. Schedule frozen before the first invocation (SHA-256 in "
              "`run-meta.json`). One `swift test` process per row, Swift Testing only, %d s bound, no retries." % (PARENT, REPAIR, PROD, TIMEOUT),
              "", "## Counts per cell (observations only)", ""] + table + [
              "", "Per-invocation records with the markers read from disk after each run: `logs/invocations.json`; marker files: `logs/markers/`. "
              "Supplementary to the main I07 run, whose packet is unchanged. Only the 10 progress rows were run.", "",
              "## Deviations", ""] + (["- " + d for d in meta["deviations"]] or ["- None."]) + [
              "", "## Limits (fixed before results)", "",
              "- The upstream test is a stress test: it races cancel() against update() 100,000 times. A parent failure "
              "shows the deadlock occurred within the time limit on this machine, not how often it occurs in an app.",
              "- A deadlock is inferred from the time limit or the external timeout plus a stalled progress marker; no thread "
              "dump is taken.",
              "- Debug build on one machine. No release build, no other scheduler conditions.",
              "- Interpretation against PLAN.md is left to review."]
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
