#if DEBUG
import CoreVideo
import Foundation
import UIKit

/// Debug builds only: feeds one image file as if it were the camera, 10 times a second.
/// Lets the app run in the Simulator, which has no camera:
///   xcrun simctl launch booted <bundle id> -UAVDStillImage /path/to/image.jpg
final class StillImageSource: @unchecked Sendable {
    static let launchArgument = "UAVDStillImage"

    let image: UIImage
    private let buffer: CVPixelBuffer
    private let queue = DispatchQueue(label: "uavdefense.still.frames", qos: .userInitiated)
    private var timer: DispatchSourceTimer?
    private var onFrame: (@Sendable (CVPixelBuffer) -> Void)?

    static func fromLaunchArguments() -> StillImageSource? {
        UserDefaults.standard.string(forKey: launchArgument).flatMap(StillImageSource.init(path:))
    }

    init?(path: String) {
        guard let (image, buffer) = PixelBufferImage.load(path: path) else { return nil }
        self.image = image
        self.buffer = buffer
    }

    func start(onFrame: @escaping @Sendable (CVPixelBuffer) -> Void) {
        self.onFrame = onFrame
        let timer = DispatchSource.makeTimerSource(queue: queue)
        timer.schedule(deadline: .now(), repeating: .milliseconds(100))
        timer.setEventHandler { [weak self] in self?.emit() }
        timer.resume()
        self.timer = timer
    }

    func stop() {
        timer?.cancel()
        timer = nil
    }

    private func emit() {
        onFrame?(buffer)
    }
}
#endif
