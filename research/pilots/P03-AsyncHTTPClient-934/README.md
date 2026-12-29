# P03 · Does the order of events matter?

[AsyncHTTPClient #934](https://github.com/swift-server/async-http-client/pull/934) · [Results](results.json) · [Sanitized logs](logs.json)

The original [upstream test](upstream-test.patch) finishes a streamed request after an early 413 response. The [additional test methods](P03PilotTests.swift) record the returned actions and compare two orders at the same status. The API calls are synchronous and the ordering is constructed.

| Scenario | Parent 4c005f95 | Repair 73d09748 |
|---|---|---|
| A · upstream 413 then finish | Assertion at line 379 in 5/5 | Passed 5/5 |
| A control · finish then 200 | Passed 5/5 | Passed 5/5 |
| B · observed 413 then finish | Assertion at line 379 in 5/5 | Passed 5/5 |
| B control · finish then 413 | Passed 5/5 | Passed 5/5 |

Compare IDs 05–08. When the response came first, the parent logged a pause request and the call to finish before the [debug assertion](https://github.com/swift-server/async-http-client/blob/4c005f955e83f888d5616e579717a36d2dfc6301/Sources/AsyncHTTPClient/ConnectionPool/HTTPRequestStateMachine.swift#L375-L388). The repair returned the request-end action and then reported request completion. With finish first, both revisions accepted the 413 without a pause.

**Proposed interpretation.** Both tests directly exercise the debug state-machine contract. B strengthens attribution because A’s control also changes the status. Among the two orders tested, a 413 alone was insufficient to produce the assertion. These observations do not measure live traffic, scheduling frequency or release builds.

## Replay context

Use the revisions in results.json, the supplied dependency pins and identical debug settings. Apply the upstream test addition to the parent and add P03PilotTests.swift to the AsyncHTTPClientTests target on both trees. Build each once with the pinned dependencies. The recorded order is the repeat schedule. Select each exact test ID in order using `swift test --skip-build -c debug --filter '<test>'` with a 120-second ceiling. Preserve failures. See [license](LICENSE.txt) and [notice](NOTICE.txt) for upstream materials.
