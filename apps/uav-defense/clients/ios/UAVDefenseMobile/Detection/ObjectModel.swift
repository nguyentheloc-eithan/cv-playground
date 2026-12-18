/// Which everyday-object model runs next to the drone model. Chosen in Settings.
/// Scores on COCO val2017: cores/object-detection/models/benchmarks/README.md.
enum ObjectModel: String, CaseIterable, Identifiable, Sendable {
    /// YOLO26s on COCO: 80 common kinds of objects, right most often.
    case accurate
    /// YOLO26s on Objects365: 365 kinds of objects, wrong more often.
    case wide

    var id: Self { self }

    /// The model file in the app bundle (Xcode compiles <name>.mlpackage to <name>.mlmodelc).
    var resource: String {
        switch self {
        case .accurate: "Everyday"
        case .wide: "Wide"
        }
    }

    var title: String {
        switch self {
        case .accurate: "Accurate"
        case .wide: "Wide"
        }
    }
}
