import CoreImage
import CoreML
import CoreVideo
import Foundation

/// One box from one model, before the two models' results are merged.
struct ModelBox: Equatable, Sendable {
    let classIndex: Int
    let label: String
    let score: Float
    /// Normalised to the frame, origin at the top left.
    let rect: CGRect
}

enum DetectorError: Error, LocalizedError {
    case badModel(String)
    case noOutput
    case pixelBuffer

    var errorDescription: String? {
        switch self {
        case .badModel(let why): "The model file is not a YOLO detector export: \(why)"
        case .noOutput: "The model returned no detections array."
        case .pixelBuffer: "Could not allocate an image buffer for the model."
        }
    }
}

/// A YOLO26 detector exported by cores/object-detection/training/export_coreml.py (nms=False).
/// The model takes a square RGB image and returns [1, N, 6] rows of x1, y1, x2, y2, score, class
/// in input pixels. YOLO26 needs no non-maximum suppression.
///
/// Not thread-safe: call `detect` from one queue (the camera's frame queue).
final class YOLODetector: @unchecked Sendable {
    /// Class names from the model's metadata, e.g. [0: "drone", 1: "bird", ...].
    let names: [Int: String]
    /// Input side in pixels.
    let side: Int

    private let model: MLModel
    private let inputName: String
    private let outputName: String
    private let context = CIContext(options: [.workingColorSpace: NSNull(), .outputColorSpace: NSNull(), .cacheIntermediates: false])
    private let pool: CVPixelBufferPool
    private let background: CIImage

    init(modelURL: URL, configuration: MLModelConfiguration) throws {
        model = try MLModel(contentsOf: modelURL, configuration: configuration)
        let description = model.modelDescription

        guard let (input, constraint) = description.inputDescriptionsByName.lazy
            .compactMap({ name, feature in feature.imageConstraint.map { (name, $0) } }).first
        else { throw DetectorError.badModel("no image input") }
        guard constraint.pixelsWide == constraint.pixelsHigh else { throw DetectorError.badModel("input is not square") }
        guard let output = description.outputDescriptionsByName.first(where: { $0.value.type == .multiArray })?.key
        else { throw DetectorError.badModel("no array output") }

        let metadata = description.metadata[.creatorDefinedKey] as? [String: String] ?? [:]
        names = Self.parseNames(metadata["names"] ?? "")
        guard !names.isEmpty else { throw DetectorError.badModel("no class names in metadata") }

        inputName = input
        outputName = output
        side = constraint.pixelsWide

        let attributes: [CFString: Any] = [
            kCVPixelBufferPixelFormatTypeKey: kCVPixelFormatType_32BGRA,
            kCVPixelBufferWidthKey: side,
            kCVPixelBufferHeightKey: side,
            kCVPixelBufferIOSurfacePropertiesKey: [String: Any](),
        ]
        var created: CVPixelBufferPool?
        CVPixelBufferPoolCreate(nil, nil, attributes as CFDictionary, &created)
        guard let created else { throw DetectorError.pixelBuffer }
        pool = created

        let grey = CGFloat(114) / 255
        background = CIImage(color: CIColor(red: grey, green: grey, blue: grey))
            .cropped(to: CGRect(x: 0, y: 0, width: side, height: side))
    }

    /// Boxes scoring at least `minimumScore`, normalised to the frame.
    func detect(_ frame: CVPixelBuffer, minimumScore: Float) throws -> [ModelBox] {
        let size = CGSize(width: CVPixelBufferGetWidth(frame), height: CVPixelBufferGetHeight(frame))
        let letterbox = Letterbox(frame: size, side: side)
        let input = try render(frame, letterbox)
        let features = try MLDictionaryFeatureProvider(dictionary: [inputName: MLFeatureValue(pixelBuffer: input)])
        let result = try model.prediction(from: features)
        guard let array = result.featureValue(for: outputName)?.multiArrayValue else { throw DetectorError.noOutput }
        return Self.decode(array, letterbox: letterbox, minimumScore: minimumScore).map {
            ModelBox(classIndex: $0.classIndex, label: names[$0.classIndex] ?? "class \($0.classIndex)", score: $0.score, rect: $0.rect)
        }
    }

    /// Draws the frame into a pooled square buffer, letterboxed like the training images.
    private func render(_ frame: CVPixelBuffer, _ letterbox: Letterbox) throws -> CVPixelBuffer {
        var output: CVPixelBuffer?
        CVPixelBufferPoolCreatePixelBuffer(nil, pool, &output)
        guard let output else { throw DetectorError.pixelBuffer }
        let scaleX = letterbox.content.width / letterbox.frame.width
        let scaleY = letterbox.content.height / letterbox.frame.height
        let placed = CIImage(cvPixelBuffer: frame)
            .transformed(by: CGAffineTransform(scaleX: scaleX, y: scaleY))
            .transformed(by: CGAffineTransform(translationX: letterbox.padLeft, y: letterbox.padBottom))
        let square = CGRect(x: 0, y: 0, width: side, height: side)
        context.render(placed.composited(over: background).cropped(to: square), to: output, bounds: square, colorSpace: nil)
        return output
    }

    // MARK: - Parsing (static so the tests can reach it)

    /// Parses Ultralytics' names metadata: "{0: 'drone', 1: 'bird', ...}".
    static func parseNames(_ text: String) -> [Int: String] {
        var names: [Int: String] = [:]
        let pattern = /(\d+)\s*:\s*['"]([^'"]*)['"]/
        for match in text.matches(of: pattern) {
            if let index = Int(match.1) { names[index] = String(match.2) }
        }
        return names
    }

    /// Reads [1, N, 6] rows (x1, y1, x2, y2, score, class in input pixels), keeps those scoring at least
    /// `minimumScore`, and maps them to the frame.
    static func decode(_ array: MLMultiArray, letterbox: Letterbox, minimumScore: Float)
        -> [(classIndex: Int, score: Float, rect: CGRect)]
    {
        let shape = array.shape.map(\.intValue)
        guard shape.count == 3, shape[2] >= 6 else { return [] }
        let strides = array.strides.map(\.intValue)

        func rows<T: BinaryFloatingPoint>(_ values: UnsafeBufferPointer<T>) -> [(Int, Float, CGRect)] {
            var found: [(Int, Float, CGRect)] = []
            for row in 0..<shape[1] {
                let base = row * strides[1]
                func value(_ column: Int) -> CGFloat { CGFloat(values[base + column * strides[2]]) }
                let score = Float(value(4))
                guard score >= minimumScore,
                      let rect = letterbox.frameRect(x1: value(0), y1: value(1), x2: value(2), y2: value(3))
                else { continue }
                found.append((Int(value(5).rounded()), score, rect))
            }
            return found
        }

        switch array.dataType {
        case .float32:
            return array.withUnsafeBufferPointer(ofType: Float.self) { rows($0) }
        case .float16:
            return array.withUnsafeBufferPointer(ofType: Float16.self) { rows($0) }
        case .double:
            return array.withUnsafeBufferPointer(ofType: Double.self) { rows($0) }
        default:
            return []
        }
    }
}
