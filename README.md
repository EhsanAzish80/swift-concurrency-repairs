# What Swift Concurrency Repairs Actually Guarantee

Practitioner technical report by [Ehsan Azish](https://orcid.org/0009-0006-6254-139X) and [Pavel Akhrameev](https://orcid.org/0009-0008-2327-3323). Version 1.2, 29 December 2026. Two completed local regression comparisons and a targeted source review of 29 production defect families. Not peer reviewed; classifications are provisional AI-assisted first-pass coding without independent human agreement scores.

[Read the report (PDF)](report/swift-concurrency-repairs-v1.2.pdf) | [Download the PDF](https://raw.githubusercontent.com/EhsanAzish80/swift-concurrency-repairs/v1.2/report/swift-concurrency-repairs-v1.2.pdf)

[Read the v1.0 HTML edition on 3nsofts](https://3nsofts.com/insights/swift-concurrency-repair-guarantees). The page, PDF and artifact ZIP were verified to return HTTP 200 on 6 November 2026.

[Archived v1.2 report and artifacts on Zenodo](https://doi.org/10.5281/zenodo.25752237) | [v1.1 archive](https://doi.org/10.5281/zenodo.25650677) | [v1.0 archive](https://doi.org/10.5281/zenodo.24005436) | [Swift Forums discussion](https://forums.swift.org/t/pitch-split-continuation/90096/15)

The v1.2 report and companion artifacts are archived on Zenodo at [10.5281/zenodo.25752237](https://doi.org/10.5281/zenodo.25752237), preserving repository snapshot `f45fd35eb66340146e91fc3e6b1a7a95ae8809f3`. The v1.2 report adds illustrative I04, I05, I06 and I07 outside the 29-family sample. The GitHub release is identified by `v1.2.0`; a journal manuscript based on v1.2 was submitted to *Software: Practice and Experience* on 29 December 2026 (manuscript **SPE-26-03214**). The archive remains a non-peer-reviewed preprint/technical report; submission does not imply acceptance. The [v1.0 PDF](report/swift-concurrency-repairs-v1.0.pdf) and `v1.0.0` tag are preserved. See [CHANGELOG.md](CHANGELOG.md), [MAINTAINERS.md](MAINTAINERS.md) and [CONTRIBUTING.md](CONTRIBUTING.md). The Zenodo v1.0 archive preserves the initial files, whose README and publication metadata predate the live-link correction; use the links above for current access. The report, original data and logs are licensed under [CC BY 4.0](LICENSES/CC-BY-4.0.txt); original scripts and research fixtures are [MIT licensed](LICENSES/MIT.txt). See [LICENSE](LICENSE) for exact scopes and third-party exceptions.

## Results and scope

- Matched repaired revisions and Kingfisher cancellation-after-attachment/no-cancellation controls passed the selected fixtures. The cancellation-before-attachment failure is a constructed deterministic ordering, not a production rate; exact counts remain in the report tables.
- Kingfisher's operative change is remembered cancellation. Intermediate `b9ab4483` retains the actor and adds the latch; its fixture passes while its parent fails in the new [paired validation](reproduction/v1.1-validation/README.md), distinct from the original lock-based comparison.
- Nuke #916 validates the immediate-subscription/memory-cache path under Swift 6; late-subscriber replay is a separate contract check.
- NIO #3453 remains disputed and excluded from the 29-family denominator.
- Pavel supplied replay, sequential TSan, concurrent component-copy mutation and Embrace probe artifacts in [PR #2](https://github.com/EhsanAzish80/swift-concurrency-repairs/pull/2). Claude Code wrote/executed the initial scripts at his direction; he reviewed and reran them in his own terminal. An [artifact audit](data/contributor-artifact-audit.json) checks sanitized hashes, metadata and counters; it is not a fresh execution. The host and clean VM record macOS 26.6.2, rather than the original macOS 27.2 record. Sequential TSan silence remains uninformative about concurrent schedules.
- P30 concerns wasted decode/cache entries, with no post-background-decode check; it does not establish stale image display.
- Nuke reentrancy and Embrace lifecycle examples are [illustrative cases](data/illustrative-cases.json) outside the targeted sample and the 29-family denominator.

The fixes passed bounded fixtures; no claim covers every schedule. The targeted corpus is not prevalence data. No implemented split-continuation comparison or executed 29-family tool benchmark is claimed. `data/detection-triage.json` separates attributed observations, reporter evidence, predictions and unknowns.

## Contributor evidence dependency

PR #2's reviewed head, [d7eea659](https://github.com/Akhrameev/swift-concurrency-repairs/tree/d7eea65959f9f8a8a43e941ae95f0ea7fbac3ae7/reproduction), is now integrated into `v1.1`. The released v1.0/v1.1 PDFs are preserved; I04 through I07 are integrated on v1.2. The release gate checks all 205 required artifact paths against their reviewed hashes; the combined manifest is regenerated after integration.

Pavel confirmed his affiliation as Independent developer and ORCID https://orcid.org/0009-0008-2327-3323 in PR #2. See [the integration plan](Docs/v1.1-artifact-integration.md) and [Embrace attribution](THIRD_PARTY_LICENSES/embrace-attribution.md). Run final validation with `python3 tools/validate_artifacts.py` without the draft-only bypass.

## Files

- `report/`: PDF, editable report content and PDF renderer.
- `research/`: separately recorded P03/P08/P28 feasibility pilots and offline observation verifiers; their integration does not change the report’s 29-family counts.
- `data/`: source-case ledger, completed reproduction summary and tool triage with separately attributed reported reruns.
- `reproduction/fixtures/`: original completed research fixtures and manifest snapshots.
- `reproduction/`: fixture installer, bounded runner, manifest diffs, completed run records and sanitized build/test logs.
- `reproduction/log-provenance.json`: raw-log and sanitized-log hashes plus the exact redaction policy. Published log bytes have different hashes from raw local logs by design.
- `THIRD_PARTY_LICENSES/`: notices for the upstream source/manifests. Upstream projects retain their respective licenses; no ownership of upstream code is claimed.

Confirmed report-wide [CRediT](https://credit.niso.org/) contributions:

Ehsan Azish — Conceptualization; Methodology; Data curation; Investigation; Writing – original draft; Writing – review & editing.

Pavel Akhrameev — Investigation (TSan mutation experiments; illustrative cases I02, I03, I04); Validation (independent reruns of Nuke #916, Kingfisher #2526, NIO #3453); Writing – review & editing.

Report-wide CRediT wording approved by Pavel Akhrameev on v1.2 PR #4.

We thank Ahmed Saeed for raising the cancellation-lock hazard in a public comment, and Pavel Akhrameev for identifying the SwiftNIO, Supabase and Vexil cases. We thank [Adam Zachary Wasserman](https://github.com/adamzwasserman) for pre-submission review and feedback; he has agreed to recuse himself from any referee request concerning this manuscript.

AI assisted retrieval, first-pass coding, fixture construction and drafting. The 29-family labels remain single-author AI-assisted first-pass coding; replay validation is not independent classification. No upstream maintainer endorsement is implied.

## Reproduction instructions (not run during publication)

Use clean, disposable source checkouts named `nio`, `nuke`, and `kingfisher` under one research root. The recorded source pairs are in `reproduction/results.json`; use the parent/repair exactly. The original environment was an M1 Max Mac Studio, 32 GB, macOS 27.2, Swift 6.4.2/Xcode 27.2. This was not a source-era toolchain comparison. Package dependency setup may need network access; the fixtures are offline.

Read `reproduction/install_fixtures.py` before using it; it edits research manifests and adds a test target. Keep unrelated work out of the disposable root. Create `logs` under that root. From `reproduction/`, install one case and invoke the saved runner with `REPRO_ROOT` pointing to the absolute research root. On the faulty Kingfisher parent the test adapter needs `-DREPRO_FAULTY`; an added complete-checking context uses `-strict-concurrency=complete`. Exact commands with placeholder roots are retained in `results.json`.

The runner's 300-second limit is a timeout, not success. Its process exit status is not a reliable summary of test outcome: inspect each generated metadata JSON `exit_code`, `timed_out`, and the test log. Do not infer that a passing shell wrapper means the test passed. Existing historical behavior of the runner is preserved for provenance.

No current Swift test is launched by the report renderer. Original v1.0 logs remain historical evidence. Separate v1.1 commit-specific validation, when completed, is recorded under `reproduction/v1.1-validation/`; second-author artifact execution remains distinct from our local checks.

## Citation and related copies

The released v1.2 preprint/technical report and artifacts are archived at [10.5281/zenodo.25752237](https://doi.org/10.5281/zenodo.25752237). Cite that DOI for version 1.2:

> Azish, E., & Akhrameev, P. (2026). *What Swift Concurrency Repairs Actually Guarantee* (Version 1.2). Zenodo. https://doi.org/10.5281/zenodo.25752237

The [v1.1 archive](https://doi.org/10.5281/zenodo.25650677), [v1.0 archive](https://doi.org/10.5281/zenodo.24005436) and [concept DOI](https://doi.org/10.5281/zenodo.24005435) remain available. Both authors’ ORCIDs are recorded in CITATION.cff and publication.json. Version 1.2 is available through the [GitHub release](https://github.com/EhsanAzish80/swift-concurrency-repairs/releases/tag/v1.2.0); the Zenodo archive remains a non-peer-reviewed preprint/technical report. The journal manuscript was submitted to *Software: Practice and Experience* on 29 December 2026 (SPE-26-03214); no acceptance is claimed. Publication locations are tracked in publication.json.

See [publication and manuscript status](Docs/publication-status.md) for the Wiley manuscript title, author identifiers, submission details and the distinction between live metadata and preserved release files.
