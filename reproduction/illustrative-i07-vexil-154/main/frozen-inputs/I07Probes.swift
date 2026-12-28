// I07 pilot. Test-only probes for Vexil #154 (continuation resumed inside a mutex that onCancel also takes).
// Same API as the upstream regression test in AsyncCurrentValueTests.swift; present on parent and repair.
// SPDX-License-Identifier: MIT (Vexil's license applies to the code exercised; see LICENSE-vexil.txt)
import Foundation
import Testing
@testable import Vexil

#if os(macOS)

struct I07Probes {

    private func record(_ event: String) {
        FileHandle.standardError.write(Data(("I07 " + event + "\n").utf8))
    }

    /// The upstream loop, unchanged except for a progress marker every 5,000 iterations,
    /// so a deadlock shows how far the loop got before it stopped.
    @Test(.timeLimit(.minutes(1)))
    func racingWithProgress() async {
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
            if (i + 1) % 5_000 == 0 {
                record("completed=\(i + 1)")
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
