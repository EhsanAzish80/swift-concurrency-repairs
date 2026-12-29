# P28 · How many address waiters resumed?

[Vapor #3536](https://github.com/vapor/vapor/pull/3536) · [Corrected results](results.json) · [Saved logs](logs.json) · [Original classifications](original-invocations.json)

Ehsan Azish launched this Claude-written runner on 25 December 2026. Codex audited the saved records and corrected the summary without executing tests again. There are 40 core probe invocations and 20 supplementary upstream invocations.

| Scenario | Parent 26a2dce4 | Repair e13d8b7f |
|---|---|---|
| I target · one waiter before publication | Passed 5/5 | Passed 5/5 |
| I control · one waiter after publication | Passed 5/5 | Passed 5/5 |
| W target · four waiters on a captured server | Resumed 1/4, failed at line 78 in 5/5 | Resumed 4/4, passed 5/5 |
| W control · one waiter on a captured server | Passed 5/5 | Passed 5/5 |
| Supplementary · upstream success | 150-second timeout 5/5, test start unobserved | Passed 5/5 |
| Supplementary · upstream failure | 150-second timeout 5/5, test start unobserved | Passed 5/5 |

The original parser matched method names against console output. The upstream tests print display names. All ten repair logs contain the corresponding named start, one passing selected test and exit zero. Corrected results retain the original outcome. The ten parent supplementary logs are empty, including their private originals. The 150-second kills cannot identify whether the selected method started or where execution stalled.

Every core run logged sameInstanceOnSecondAccess=true. The parent default HTTP provider already caches its adapter in application storage. See Sources/Vapor/HTTP/Server/Application+HTTP+Server.swift at the first-parent SHA in results.json. The plan's prediction of distinct instances was incorrect for these sequential accesses. This probe does not establish the general factory-caching defect or concurrent identity behavior.

The four-waiter target consistently recorded one resumption on the parent and four on the repair. Both one-waiter controls passed. This supports a difference in observed completion within the ten-second window.

The [probe](P28ServerProbes.swift) schedules unstructured waiter tasks and sleeps 300 ms before starting the server. It never acknowledges that all four continuations registered. The waitersStarted marker cannot prove registration order. Stranded tasks are never awaited. Optional ports are collected using try?, and the equality check permits missing ports. The probe does not validate a live bound port. It cannot establish a mechanism trace, completion beyond the window or production frequency. The compound repair was tested as a whole.

Both trees used SwiftPM debug, Swift 6.4.4, identical dependency revisions and deployment triple arm64-apple-macosx27.0. Dependencies were resolved through local mirrors with tags after the repair's committer date removed. This reconstructs a graph without proving it matches upstream's historical graph. Three earlier setup attempts stopped before any test invocation. See [provenance](provenance.json) for amendments. The [frozen plan](PLAN.md) retains its superseded identity prediction.

Both upstream test files were copied unchanged from the repair onto the parent. Each tree received the same probe. The local audit checked every tracked source file against Git, both dependency checkouts, successful build records, hashes and the ZIP against its extracted folder.

Run python3 -B research/verify.py from the repository root to check the public evidence. Decoded logs have public SHA-256 hashes. Additional redaction replaces case-insensitive paths missed by the original sanitizer. Original raw/sanitized hash pairs remain in hashes.json. Private originals and the original ZIP remain intact.

Pavel, please review the corrected classifications and limits on registration order, port validity and identity. This known family remains outside the fresh evaluation sample. No independent second-operator run or author agreement is claimed.
