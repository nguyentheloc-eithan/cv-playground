import CoreMotion
import Foundation
import os

/// Tells whether the phone is turning fast. Frames taken then are blurred and give false drone boxes, so they do
/// not count towards the alarm. Uses the gyroscope (no permission needed). Always "steady" in the Simulator.
final class MotionGate: @unchecked Sendable {
    /// Turning faster than this (radians per second, about 30° a second) counts as moving.
    static let limit = 0.5
    /// Frames this soon after fast turning still count as moving (the picture settles).
    static let settle: TimeInterval = 0.3

    private let manager = CMMotionManager()
    private let queue = OperationQueue()
    private let movingUntil = OSAllocatedUnfairLock(initialState: TimeInterval(0))

    func start() {
        guard manager.isDeviceMotionAvailable, !manager.isDeviceMotionActive else { return }
        manager.deviceMotionUpdateInterval = 1.0 / 30
        manager.startDeviceMotionUpdates(to: queue) { [movingUntil] motion, _ in
            guard let rate = motion?.rotationRate else { return }
            let speed = (rate.x * rate.x + rate.y * rate.y + rate.z * rate.z).squareRoot()
            if speed > Self.limit {
                let until = ProcessInfo.processInfo.systemUptime + Self.settle
                movingUntil.withLock { $0 = until }
            }
        }
    }

    func stop() {
        manager.stopDeviceMotionUpdates()
    }

    var isMoving: Bool {
        ProcessInfo.processInfo.systemUptime < movingUntil.withLock { $0 }
    }
}
