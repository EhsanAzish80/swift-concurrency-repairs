# I07 · Vexil #154 evidence for v1.2

Both runs were executed by hand by Ehsan Azish using runners and probes written by Claude. The operator launched automated builds and test invocations. These are operator-executed runs. They supply no independent human classification, co-author approval or second-operator replication. This preparation audit reads the sanitized review packets and performs no Swift execution.

| Folder | Contents |
|---|---|
| main/ | Unchanged sanitized main packet, with 30 invocations, its frozen plan and probe v1 |
| progress/ | Unchanged sanitized supplementary packet, with 10 invocations and disk markers |
| runner/ | Verified run_i07.py and its as-run inputs/PLAN.md and inputs/I07Probes.swift |
| runner-progress/ | Verified run_i07b.py and its as-run inputs/PLAN.md and inputs/I07Probes.swift v2 |

The main runner SHA-256 is 14dfd4a5651798f85e8e175b2e9182822dc4c41b702b60237f64e17d80664563. The progress runner SHA-256 is 16999b3d1af8898f96bbd648b1e2d8c2d4642a972be17732f797f89e5d455d50. Each runner and input was checked against that packet's run-meta.json before copying. The probes also match the frozen-inputs copies byte for byte.

The pair is parent 0e608b5394e0bcfe2a469c82fdc255cd964c7a6e, the upstream failing-test commit, and repair 8a7dd58dfca8652bfd140edef03174985b42a03b, its direct child. The [PR](https://github.com/unsignedapps/Vexil/pull/154) merge commit is a different revision. Only Sources/Vexil/Utilities/AsyncCurrentValue.swift changes between the tested revisions. The upstream regression test was not overlaid or edited. Both builds add a test-only I07Probes.swift. Package.resolved is the upstream shipped lockfile, retained here with its hash checked against both setup records.

Both packets record Mac13,1, Apple M1 Max, 32 GiB RAM, macOS 27.3 (26C62), Xcode 27.3 (27C47), SDK 27.3 and Swift 6.4.4. Separate SwiftPM debug builds use identical recorded dependency revisions. No production source or upstream-test modification was reported. These assertions are checked against packet hashes and independently retrieved upstream source, without opening private raw run folders.

| Observation | Parent | Repair |
|---|---|---|
| Main upstream stress test | Five external 150-second timeouts | Five passes |
| Sequential update before cancellation | Five passes | Five passes |
| Main progress probe v1 | Five external 150-second timeouts | Five passes |
| Separate progress probe v2 | Five external 150-second timeouts | Five passes, each finished 100,000 iterations |

Every parent timeout log is empty. The main target's filter selects a suite with exactly one discovered upstream regression method. The saved timeouts cannot prove native entry into that method. The v2 probe records started to disk in all five parent runs. Four last record completed=10 and none reach completed=100. The fifth records only started. This bounds recorded milestones. It does not locate an exact blocked instruction, prove a lock cycle through a thread dump or estimate production frequency. The v2 marker writes change instrumentation and can change timing. The native one-minute time limit did not end the parent invocations before the external kill. Its cause is unverified.

The source-supported mechanism, checklist citations, upstream roles and current star count are recorded in [the source verification record](../../data/i07-verification.json). Vexil is below the 500-star scouting threshold. I07 stays outside the targeted sample and 29-family denominator.

Run python3 -B reproduction/illustrative-i07-vexil-154/verify.py from the repository root for an offline integrity and observation check. It reads files only. Full packet sizes are approximately 122 KB and 117 KB, including build logs, each below the CONTRIBUTING.md limit of about 500 KB per run. No release asset is needed or published. Original sanitized packets remain unchanged. Source license notices are preserved.

Ehsan Azish confirmed the acknowledgment wording for Ahmed Saeed and Pavel Akhrameev on 29 December 2026. The report and data entry record those credits. Ahmed’s public-comment URL was not supplied; no independent check of that comment is claimed.
