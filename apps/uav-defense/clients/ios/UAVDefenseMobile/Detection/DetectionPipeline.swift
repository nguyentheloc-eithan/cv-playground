import CoreML
import CoreVideo
import Foundation
import os

enum PipelineError: Error, LocalizedError {
    case modelsMissing([String])

    var errorDescription: String? {
        switch self {
        case .modelsMissing(let names):
            "Missing from the app: \(names.map { "\($0).mlpackage" }.joined(separator: ", ")). "
                + "Run scripts/copy_models.sh, then build again."
        }
    }
}

/// Runs the drone model and the everyday-object model on each camera frame and merges their boxes.
/// Called from the camera's frame queue only.
final class DetectionPipeline: @unchecked Sendable {
    /// The lowest score kept. The confidence slider filters above this on the main thread.
    static let minimumScore: Float = 0.15
    /// An everyday box that overlaps a drone-model box this much is hidden (the drone model knows aircraft better).
    static let overlapToHide: CGFloat = 0.5
    static let modelNames = ["Drone", "Everyday"]

    let drone: YOLODetector
    let everyday: YOLODetector
    private let everydayOn = OSAllocatedUnfairLock(initialState: true)

    init(drone: YOLODetector, everyday: YOLODetector) {
        self.drone = drone
        self.everyday = everyday
    }

    /// Loads Drone.mlmodelc and Everyday.mlmodelc from the app bundle (Xcode compiles the .mlpackage files).
    /// Slow the first time on a phone (the Neural Engine prepares the model): call it off the main thread.
    static func loadFromBundle(_ bundle: Bundle = .main, computeUnits: MLComputeUnits = .all) throws -> DetectionPipeline {
        let urls = modelNames.map { bundle.url(forResource: $0, withExtension: "mlmodelc") }
        let missing = zip(modelNames, urls).filter { $0.1 == nil }.map(\.0)
        guard missing.isEmpty, let droneURL = urls[0], let everydayURL = urls[1] else {
            throw PipelineError.modelsMissing(missing)
        }
        let configuration = MLModelConfiguration()
        configuration.computeUnits = computeUnits
        return DetectionPipeline(
            drone: try YOLODetector(modelURL: droneURL, configuration: configuration),
            everyday: try YOLODetector(modelURL: everydayURL, configuration: configuration)
        )
    }

    func setEverydayEnabled(_ on: Bool) {
        everydayOn.withLock { $0 = on }
    }

    func process(_ frame: CVPixelBuffer) throws -> FrameResult {
        let size = CGSize(width: CVPixelBufferGetWidth(frame), height: CVPixelBufferGetHeight(frame))

        let droneStart = ContinuousClock.now
        let droneBoxes = try drone.detect(frame, minimumScore: Self.minimumScore)
        let droneMilliseconds = Self.milliseconds(since: droneStart)

        var everydayBoxes: [ModelBox] = []
        var everydayMilliseconds: Double?
        if everydayOn.withLock({ $0 }) {
            let start = ContinuousClock.now
            everydayBoxes = try everyday.detect(frame, minimumScore: Self.minimumScore)
            everydayMilliseconds = Self.milliseconds(since: start)
        }

        return FrameResult(
            detections: Self.merge(droneModel: droneBoxes, everydayModel: everydayBoxes),
            frameSize: size,
            droneMilliseconds: droneMilliseconds,
            everydayMilliseconds: everydayMilliseconds,
            time: Date()
        )
    }

    /// Everyday classes a drone is often taken for. They never cancel a drone-model box.
    static let skyLookalikes: Set<String> = ["airplane", "bird", "kite"]

    /// Merges the two models' boxes:
    /// 1. A drone-model box is dropped when the everyday model sees the same box (overlap ≥ 0.5) more confidently
    ///    as a ground thing (keyboard, phone, person, ...): it is that thing, not a drone.
    /// 2. The rest become `.drone` or `.aerial`.
    /// 3. Everyday boxes become `.object`, unless they overlap a kept drone-model box (the same thing seen twice,
    ///    e.g. COCO "kite" on a drone).
    static func merge(droneModel: [ModelBox], everydayModel: [ModelBox]) -> [Detection] {
        let groundObjects = everydayModel.filter { !skyLookalikes.contains($0.label) }
        let droneModel = droneModel.filter { box in
            !groundObjects.contains { $0.score > box.score && $0.rect.iou(box.rect) >= overlapToHide }
        }
        var detections: [Detection] = []
        for box in droneModel {
            let kind: DetectionKind = box.label.lowercased() == "drone" ? .drone : .aerial
            detections.append(Detection(id: detections.count, label: box.label, confidence: box.score, rect: box.rect, kind: kind))
        }
        for box in everydayModel where !droneModel.contains(where: { $0.rect.iou(box.rect) >= overlapToHide }) {
            detections.append(Detection(id: detections.count, label: box.label, confidence: box.score, rect: box.rect, kind: .object))
        }
        return detections
    }

    private static func milliseconds(since start: ContinuousClock.Instant) -> Double {
        let elapsed = start.duration(to: .now).components
        return Double(elapsed.seconds) * 1000 + Double(elapsed.attoseconds) / 1e15
    }
}
