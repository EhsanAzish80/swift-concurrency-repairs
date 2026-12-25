// Test-only control adapted from the Nuke #898 progressive decoding test.
// Copyright (c) 2015-2026 Alexander Grebenyuk. MIT license in inputs/LICENSE.
import Foundation
import Testing
@testable import Nuke

@Suite(.timeLimit(.minutes(5)))
struct P08QueueControl {
    @Test @ImagePipelineActor func previewRunsBeforeFinalFailure() async throws {
        final class FailingFinalImageDecoder: ImageDecoding, @unchecked Sendable {
            private let decoder = ImageDecoders.Default()

            func decode(_ data: Data) throws -> ImageContainer {
                throw MockError(description: "decoder-failed")
            }

            func decodePartiallyDownloadedData(_ data: Data) -> ImageContainer? {
                decoder.decodePartiallyDownloadedData(data)
            }
        }

        let loader = MockProgressiveDataLoader()
        let cache = MockImageCache()
        let factory = MockProcessorFactory()
        let pipeline = ImagePipeline {
            $0.dataLoader = loader
            $0.imageCache = cache
            $0.isProgressiveDecodingEnabled = true
            $0.isStoringPreviewsInMemoryCache = true
            $0.progressiveDecodingInterval = 0
            $0.imageProcessingQueue = TaskQueue(maxConcurrentOperationCount: 1)
            $0.makeImageDecoder = { _ in FailingFinalImageDecoder() }
        }
        let queue = pipeline.configuration.imageProcessingQueue
        queue.isSuspended = true
        defer { queue.isSuspended = false }
        let request = ImageRequest(url: Test.url, processors: [factory.make(id: "1")])
        let task = pipeline.imageTask(with: request)
        let pending = await queue.waitForOperations(count: 1) {}
        try #require(pending.count == 1)
        try #require(pending.first?.isCancelled == false)
        try #require(factory.numberOfProcessorsApplied == 0)
        print("P08 queued=1 cancelled=false applied=0")

        // Release the eligible preview before sending the remaining chunks.
        queue.isSuspended = false
        await queue.waitUntilAllOperationsAreFinished()
        try #require(factory.numberOfProcessorsApplied == 1)
        print("P08 beforeFinalFailure applied=1")

        loader.resumeServingChunks(2)
        do {
            _ = try await task.response
            Issue.record("Expected the final decoder to fail")
        } catch ImagePipeline.Error.decodingFailed(_, _, let underlying) {
            try #require((underlying as? MockError)?.description == "decoder-failed")
            print("P08 finalDecodeFailed=true")
        }
    }
}
