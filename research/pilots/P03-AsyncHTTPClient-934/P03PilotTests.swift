// P03 pilot. Test-only observations for AsyncHTTPClient #934.
// The API sequence follows the upstream regression (see NOTICE.txt and LICENSE.txt).
// SPDX-License-Identifier: Apache-2.0
import Foundation
import NIOCore
import NIOHTTP1
import XCTest

@testable import AsyncHTTPClient

final class P03PilotTests: XCTestCase {
    func testFinishBefore200() throws { try drive(status: .ok, headFirst: false) }
    func test413BeforeFinish() throws { try drive(status: .payloadTooLarge, headFirst: true) }
    func testFinishBefore413() throws { try drive(status: .payloadTooLarge, headFirst: false) }

    private enum Mismatch: Error { case unexpectedAction }

    private func record(_ event: String) {
        FileHandle.standardError.write(Data(("P03 " + event + "\n").utf8))
    }

    // Stop on a wrong precondition. A later trap must never obscure an earlier failure.
    private func check(
        _ actual: HTTPRequestStateMachine.Action,
        _ expected: HTTPRequestStateMachine.Action,
        _ event: String
    ) throws {
        guard actual == expected else {
            XCTFail("Unexpected action at \(event): \(actual)")
            throw Mismatch.unexpectedAction
        }
        record(event)
    }

    private func drive(status: HTTPResponseStatus, headFirst: Bool) throws {
        var machine = HTTPRequestStateMachine(isChannelWritable: true)
        let request = HTTPRequestHead(version: .http1_1, method: .POST, uri: "/")
        let metadata = RequestFramingMetadata(connectionClose: false, body: .stream)
        let response = HTTPResponseHead(version: .http1_1, status: status)
        let part = IOData.byteBuffer(ByteBuffer(bytes: 0...3))
        try check(machine.startRequest(head: request, metadata: metadata),
                  .sendRequestHead(request, sendEnd: false), "requestHead")
        try check(machine.headSent(),
                  .notifyRequestHeadSendSuccessfully(resumeRequestBodyStream: true, startIdleTimer: false),
                  "producerResumed")
        try check(machine.requestStreamPartReceived(part, promise: nil),
                  .sendBodyPart(part, nil), "bodyPart")
        // These are synchronous calls. Their order is the entire scheduling intervention.
        if headFirst {
            try check(machine.channelRead(.head(response)),
                      .forwardResponseHead(response, pauseRequestBodyStream: true),
                      "response=\(status.code) pause=true")
        }
        record("callingFinish")
        let result = machine.requestStreamFinished(trailers: nil, promise: nil)
        try check(result, .sendRequestEnd(trailers: nil, nil, .none), "sendRequestEnd")
        if !headFirst {
            try check(machine.channelRead(.head(response)),
                      .forwardResponseHead(response, pauseRequestBodyStream: false),
                      "response=\(status.code) pause=false")
        }
        try check(machine.channelRead(.end(nil)),
                  .forwardResponseEnd(.requestDone, [], nil), "responseEnd=requestDone")
    }
}
