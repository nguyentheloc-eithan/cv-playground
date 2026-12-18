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

/// Runs the drone model and the chosen everyday-object model on each camera frame and merges their boxes.
/// Called from the camera's frame queue only.
final class DetectionPipeline: @unchecked Sendable {
    /// The lowest score kept. The confidence slider filters above this on the main thread.
    static let minimumScore: Float = 0.15
    /// An everyday box that overlaps a drone-model box this much is hidden (the drone model knows aircraft better).
    static let overlapToHide: CGFloat = 0.5
    static let droneModelName = "Drone"
    static var modelNames: [String] { [droneModelName] + ObjectModel.allCases.map(\.resource) }

    private struct ObjectsSetting {
        var on = true
        var model = ObjectModel.accurate
    }

    let drone: YOLODetector
    private let objectModels: [ObjectModel: YOLODetector]
    private let objectsSetting = OSAllocatedUnfairLock(initialState: ObjectsSetting())

    init(drone: YOLODetector, objectModels: [ObjectModel: YOLODetector]) {
        precondition(ObjectModel.allCases.allSatisfy { objectModels[$0] != nil }, "every object model is needed")
        self.drone = drone
        self.objectModels = objectModels
    }

    /// Loads Drone.mlmodelc and every object model from the app bundle (Xcode compiles the .mlpackage files).
    /// Slow the first time on a phone (the Neural Engine prepares the models): call it off the main thread.
    static func loadFromBundle(_ bundle: Bundle = .main, computeUnits: MLComputeUnits = .all) throws -> DetectionPipeline {
        let urls = modelNames.map { bundle.url(forResource: $0, withExtension: "mlmodelc") }
        let missing = zip(modelNames, urls).filter { $0.1 == nil }.map(\.0)
        guard missing.isEmpty else { throw PipelineError.modelsMissing(missing) }
        let url = Dictionary(uniqueKeysWithValues: zip(modelNames, urls.compactMap { $0 }))
        let configuration = MLModelConfiguration()
        configuration.computeUnits = computeUnits
        var objectModels: [ObjectModel: YOLODetector] = [:]
        for model in ObjectModel.allCases {
            objectModels[model] = try YOLODetector(modelURL: url[model.resource]!, configuration: configuration)
        }
        return DetectionPipeline(
            drone: try YOLODetector(modelURL: url[droneModelName]!, configuration: configuration),
            objectModels: objectModels
        )
    }

    /// The detector behind an object-model setting.
    func objects(_ model: ObjectModel) -> YOLODetector {
        objectModels[model]!
    }

    func setObjectsEnabled(_ on: Bool) {
        objectsSetting.withLock { $0.on = on }
    }

    /// Takes effect from the next frame.
    func setObjectModel(_ model: ObjectModel) {
        objectsSetting.withLock { $0.model = model }
    }

    func process(_ frame: CVPixelBuffer) throws -> FrameResult {
        let size = CGSize(width: CVPixelBufferGetWidth(frame), height: CVPixelBufferGetHeight(frame))

        let droneStart = ContinuousClock.now
        let droneBoxes = try drone.detect(frame, minimumScore: Self.minimumScore)
        let droneMilliseconds = Self.milliseconds(since: droneStart)

        var everydayBoxes: [ModelBox] = []
        var everydayMilliseconds: Double?
        let setting = objectsSetting.withLock { $0 }
        if setting.on {
            let start = ContinuousClock.now
            everydayBoxes = try objects(setting.model).detect(frame, minimumScore: Self.minimumScore)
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

    /// Everyday classes a drone is often taken for, in COCO and Objects365 names. They never cancel a drone-model box.
    static let skyLookalikes: Set<String> = [
        "airplane", "bird", "kite", "helicopter", "balloon", "hotair balloon",
        "wild bird", "pigeon", "parrot", "duck", "eagle", "goose", "swan",
    ]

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
