import CoreGraphics
import Foundation

/// What a box means to the operator. Only `.drone` can raise the alarm.
enum DetectionKind: Sendable {
    /// Drone model, class "drone".
    case drone
    /// Drone model, bird / airplane / helicopter: shown, never alarms.
    case aerial
    /// Everyday-object model (80 COCO classes: person, cup, laptop, ...).
    case object
}

struct Detection: Identifiable, Equatable, Sendable {
    let id: Int
    let label: String
    let confidence: Float
    /// Normalised to the camera frame (0...1), origin at the top left, portrait.
    let rect: CGRect
    let kind: DetectionKind
}

/// Everything the detectors found in one camera frame.
struct FrameResult: Sendable {
    let detections: [Detection]
    /// Frame size in pixels, portrait.
    let frameSize: CGSize
    let droneMilliseconds: Double
    /// nil when the everyday model was switched off for this frame.
    let everydayMilliseconds: Double?
    let time: Date
}

extension CGRect {
    /// Intersection over union of two boxes.
    func iou(_ other: CGRect) -> CGFloat {
        let overlap = intersection(other)
        guard !overlap.isNull, overlap.width > 0, overlap.height > 0 else { return 0 }
        let inter = overlap.width * overlap.height
        return inter / (width * height + other.width * other.height - inter)
    }
}
