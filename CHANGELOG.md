# Changelog

## v1.2 - 29 December 2026

- Confirm the Ahmed Saeed and Pavel Akhrameev acknowledgments, and thank Adam Zachary Wasserman for pre-submission review and feedback, recording his agreement to recuse himself from any referee request.

- Add illustrative case I07 (Vexil #154), with operator-executed stress comparisons, a sequential control and a separate disk-progress rerun, outside the 29-family denominator.
- Add a cancellation-lock review question with Swift standard library, SwiftNIO, Supabase, Kingfisher and Vapor source support, distinguishing lock ordering from delivery ordering.

- Add illustrative I05 (supabase-swift #1578) and I06 (swift-service-lifecycle #177), with matching hand-run outcomes from both authors on separate machines and toolchains, outside the 29-family denominator.
- Extend the review guidance with post-await ownership checks and preservation of an operation’s result or error; retain the I06 timeout and unknown-error limits.

- Add illustrative case I04 (flutter/packages #13037), contributed by Pavel Akhrameev.
- Record upstream authorship and review roles; no report co-author involvement was found in the checked upstream roles (24 December 2026). I04 remains outside the 29-family denominator.
- Disclose Claude Code execution at Pavel’s direction and his hand reruns; retain the purchase-step failures and outcome-test limits.

## 1.1 - 15 December 2026

Corrections to public v1.0 claims and presentation, credited to Pavel Akhrameev's review:

- Correct the absence-of-TSan statement: Akhrameev reports zero reports on sequential replay reruns; this is uninformative about concurrent schedules. Add an early lifecycle/TSan section and separately attributed concurrent component-copy mutations (lock removed: race reported; latch removed: silent cancellation loss). Contributor artifacts now supply commands, counts and sanitized logs with separate human reruns; triage distinguishes an artifact audit from new execution.
- Correct the Kingfisher #2526 explanation: remembered cancellation is operative. Verified intermediate actor-retaining `b9ab4483` introduces the latch; retain verified separate parent/intermediate fixture evidence rather than attributing the effect to actor-to-lock replacement.
- Correct P30 / Kingfisher #2497: no check after background decode. Remaining consequences are wasted decode and a memory-cache entry, not a stale image on screen. Recode the ledger, appendix and review guidance accordingly.
- Correct rate-like framing: lead with matched repaired/control outcomes, identify constructed deterministic ordering, and keep repetition counts in tables with an explicit forced-ordering caveat.
- Add Nuke `08e6441b` actor reentrancy and its upstream gated regression test; cite the full SHA and source lines, with before/after verification recorded separately.
- Keep this Nuke example, Embrace #905 / #904 and the other Embrace lifecycle cases outside the targeted sample and its 29-family denominator. Record current PR status and disclose that the proposed Embrace fix author is a report co-author. The #632 and #450 references and revision pairs are now verified, with bounded contributor probe evidence.
- Add the reported independent second-author reruns of Nuke #916, Kingfisher #2526 and disputed NIO #3453, preserving the NIO negative result. Contributor logs support the matching outcomes, on a different recorded OS; the VM uses the same OS as the contributor host.
- Correct authorship/disclosure: add Pavel Akhrameev as co-author and maintainer, his confirmed CRediT roles Investigation and Validation, and distinguish human responsibility from AI-assisted coding. The ledger labels remain single-author AI-assisted first-pass coding, without blind second coding or an agreement score.
- Update v1.1 citation/publication/report metadata, add maintainer ownership and contribution rules, export consistent Markdown from canonical JSON, regenerate and visually inspect the v1.1 PDF, and record URL/commit checks and unresolved items.

The `v1.0.0` tag, original logs/fixtures and v1.0 PDF are preserved. v1.1 is archived at https://doi.org/10.5281/zenodo.25650677; no arXiv or Swift Forums update is claimed here. Repository maintainership documentation does not grant GitHub access.

## 1.0.0 - 6 November 2026

Initial public technical report and reproduction companion. Reproduce that version from tag `v1.0.0`.
