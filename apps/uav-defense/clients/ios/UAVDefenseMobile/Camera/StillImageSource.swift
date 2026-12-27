#if DEBUG
import CoreVideo
import Foundation
import UIKit

/// Debug builds only: feeds an image, or a folder of video frames, as if it were the camera.
/// Lets the app run in the Simulator, which has no camera:
///   xcrun simctl launch booted <bundle id> -UAVDStillImage /path/to/image.jpg
/// A folder is played in file-name order at 10 frames a second, in real time: slow detection skips frames.
/// The last frame stays.
final class StillImageSource: @unchecked Sendable {
    static let launchArgument = "UAVDStillImage"
    private static let framesPerSecond = 10.0

    /// The first picture.
    let image: UIImage
    private let files: [String]
    private var buffer: CVPixelBuffer
    private var shown = 0
    private var startedAt: TimeInterval = 0
    private let queue = DispatchQueue(label: "uavdefense.still.frames", qos: .userInitiated)
    private var timer: DispatchSourceTimer?
    private var onFrame: (@Sendable (CVPixelBuffer) -> Void)?
    /// Called when a folder moves on to its next picture.
    var onImage: (@Sendable (UIImage) -> Void)?

    static func fromLaunchArguments() -> StillImageSource? {
        UserDefaults.standard.string(forKey: launchArgument).flatMap(StillImageSource.init(path:))
    }

    init?(path: String) {
        let names = (try? FileManager.default.contentsOfDirectory(atPath: path))?.filter { $0.hasSuffix(".jpg") }.sorted()
        files = names.map { $0.map { path + "/" + $0 } } ?? [path]
        guard let first = files.first, let (image, buffer) = PixelBufferImage.load(path: first) else { return nil }
        self.image = image
        self.buffer = buffer
    }

    func start(onFrame: @escaping @Sendable (CVPixelBuffer) -> Void) {
        self.onFrame = onFrame
        startedAt = ProcessInfo.processInfo.systemUptime
        let timer = DispatchSource.makeTimerSource(queue: queue)
        timer.schedule(deadline: .now(), repeating: 1 / Self.framesPerSecond)
        timer.setEventHandler { [weak self] in self?.emit() }
        timer.resume()
        self.timer = timer
    }

    func stop() {
        timer?.cancel()
        timer = nil
    }

    private func emit() {
        let elapsed = ProcessInfo.processInfo.systemUptime - startedAt
        let due = min(Int(elapsed * Self.framesPerSecond), files.count - 1)
        if due != shown, let (image, next) = PixelBufferImage.load(path: files[due]) {
            shown = due
            buffer = next
            onImage?(image)
        }
        onFrame?(buffer)
    }
}
#endif
