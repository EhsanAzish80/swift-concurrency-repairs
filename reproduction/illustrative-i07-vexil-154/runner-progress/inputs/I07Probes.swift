// I07 pilot (progress rerun, v2). Test-only probes for Vexil #154 (continuation resumed inside a mutex that onCancel also takes).
// Same API as the upstream regression test in AsyncCurrentValueTests.swift; present on parent and repair.
// SPDX-License-Identifier: MIT (Vexil's license applies to the code exercised; see LICENSE-vexil.txt)
import Foundation
import Testing
@testable import Vexil

#if os(macOS)

struct I07Probes {

    private func record(_ event: String) {
        FileHandle.standardError.write(Data(("I07 " + event + "\n").utf8))
        mark(event)
    }

    /// v2: also append each marker to the file named by I07_MARKER_FILE, opened and closed per write, so the markers
    /// reach the kernel and survive the process being killed. stderr output is lost when `swift test` is killed.
    private func mark(_ event: String) {
        guard let path = ProcessInfo.processInfo.environment["I07_MARKER_FILE"] else { return }
        if !FileManager.default.fileExists(atPath: path) {
            FileManager.default.createFile(atPath: path, contents: nil)
        }
        if let handle = FileHandle(forWritingAtPath: path) {
            handle.seekToEndOfFile()
            handle.write(Data((event + "\n").utf8))
            handle.closeFile()
        }
    }

    /// The upstream loop, unchanged except for progress markers (after iteration 1, 10, 100, then every 1,000),
    /// so a deadlock shows how far the loop got before it stopped.
    @Test(.timeLimit(.minutes(1)))
    func racingWithProgress() async {
        record("started")
        for i in 0 ..< 100_000 {
            let currentValue = AsyncCurrentValue<FlagChange>(.all)
            let consumingTask = Task {
                var iterator = currentValue.stream.makeAsyncIterator()
                _ = await iterator.next(isolation: nil)
                _ = await iterator.next(isolation: nil)
            }
            await Task.yield()
            await Task.yield()
            await Task.yield()
            let updateTask = Task.detached { currentValue.update { _ in } }
            consumingTask.cancel()
            await updateTask.value
            await consumingTask.value
            let done = i + 1
            if done == 1 || done == 10 || done == 100 || done % 1_000 == 0 {
                record("completed=\(done)")
            }
        }
        record("finished=100000")
    }

    /// Control: identical setup and iteration count, but the update completes before cancel() is called,
    /// so cancellation never races the resume. Expected to pass on both revisions.
    @Test(.timeLimit(.minutes(1)))
    func sequentialUpdateThenCancel() async {
        for i in 0 ..< 100_000 {
            let currentValue = AsyncCurrentValue<FlagChange>(.all)
            let consumingTask = Task {
                var iterator = currentValue.stream.makeAsyncIterator()
                _ = await iterator.next(isolation: nil)
                _ = await iterator.next(isolation: nil)
            }
            await Task.yield()
            await Task.yield()
            await Task.yield()
            let updateTask = Task.detached { currentValue.update { _ in } }
            await updateTask.value
            consumingTask.cancel()
            await consumingTask.value
            if (i + 1) % 25_000 == 0 {
                record("completed=\(i + 1)")
            }
        }
        record("finished=100000")
    }
}

#endif
