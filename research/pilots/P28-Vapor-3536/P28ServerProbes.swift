// P28 pilot. Test-only probes for Vapor #3536 (server identity and listening-address waiters).
// Uses only API present on both the parent and the repair. No production code is changed.
// SPDX-License-Identifier: MIT (Vapor's license applies to the code exercised; see LICENSE.txt)
@testable import Vapor
import VaporTesting
import ServiceLifecycle
import NIOCore
import Testing
import Foundation

/// Two factors, varied one at a time:
/// - instance: `captured` keeps one `app.server` value for run() and every waiter;
///             `perAccess` reads `app.server` again for run() and for each waiter (as the upstream test does).
/// - waiters:  1 or 4.
/// Ordering is constructed: waiters start first and are given 300 ms to park, then run() starts.
/// The identity control instead waits for the address to be published before asking a fresh instance.
/// A stranded waiter is never awaited: each probe counts resumptions until a 10 s deadline, then reports.
@Suite("P28 server probes")
struct P28ServerProbes {

    @Test(.timeLimit(.minutes(1)))
    func capturedOneWaiter() async throws { try await probe(perAccess: false, waiters: 1, waitersFirst: true) }

    @Test(.timeLimit(.minutes(1)))
    func capturedFourWaiters() async throws { try await probe(perAccess: false, waiters: 4, waitersFirst: true) }

    @Test(.timeLimit(.minutes(1)))
    func perAccessOneWaiterBeforePublication() async throws { try await probe(perAccess: true, waiters: 1, waitersFirst: true) }

    @Test(.timeLimit(.minutes(1)))
    func perAccessOneWaiterAfterPublication() async throws { try await probe(perAccess: true, waiters: 1, waitersFirst: false) }

    private func record(_ event: String) {
        FileHandle.standardError.write(Data(("P28 " + event + "\n").utf8))
    }

    private func probe(perAccess: Bool, waiters count: Int, waitersFirst: Bool) async throws {
        try await withApp { app in
            app.serverConfiguration.address = .hostname("127.0.0.1", port: 0)
            try await app.boot()

            let captured = app.server
            let server: @Sendable () -> any Server = { perAccess ? app.server : captured }
            record("sameInstanceOnSecondAccess=\((app.server as AnyObject) === (app.server as AnyObject))")

            let resumed = Resumed()
            func startWaiters() {
                for _ in 0..<count {
                    let s = server()
                    Task {
                        let port = try? await s.listeningAddress.port
                        await resumed.add(port)
                    }
                }
            }

            try await withThrowingTaskGroup(of: Void.self) { group in
                if waitersFirst {
                    startWaiters()
                    try await Task.sleep(for: .milliseconds(300))
                    record("waitersStarted=\(count) beforeRun=true")
                    let runner = server()
                    group.addTask { try? await runner.run() }
                } else {
                    let runner = server()
                    group.addTask { try? await runner.run() }
                    _ = try await runner.listeningAddress
                    record("addressPublishedBeforeWaiters=true")
                    startWaiters()
                }

                let deadline = ContinuousClock.now + .seconds(10)
                while await resumed.ports.count < count, ContinuousClock.now < deadline {
                    try await Task.sleep(for: .milliseconds(20))
                }
                let ports = await resumed.ports
                record("resumed=\(ports.count)/\(count) distinctPorts=\(Set(ports.map { $0 ?? -1 }).count)")
                #expect(ports.count == count, "waiters resumed: \(ports.count) of \(count)")
                #expect(Set(ports.map { $0 ?? -1 }).count <= 1, "waiters disagreed about the port")
                group.cancelAll()
            }
        }
    }
}

private actor Resumed {
    var ports: [Int?] = []
    func add(_ port: Int?) { ports.append(port) }
}
