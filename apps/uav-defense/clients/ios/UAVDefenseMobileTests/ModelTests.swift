import CoreML
import XCTest
@testable import UAVDefenseMobile

/// Runs the real models from the app bundle on still images. Skipped when the models were not copied in
/// (scripts/copy_models.sh) or the images are not given. scripts/test.sh passes the images:
///   UAVD_TEST_OBJECTS_IMAGE  a street photo with a bus and people (Ultralytics' bus.jpg)
///   UAVD_TEST_DRONE_IMAGE    a frame from the drone evaluation set
final class ModelTests: XCTestCase {
    private static let pipeline: Result<DetectionPipeline, Error> = Result {
        // The Simulator has no Neural Engine; on a phone .all is used.
        try DetectionPipeline.loadFromBundle(Bundle.main, computeUnits: .cpuOnly)
    }

    private func pipeline() throws -> DetectionPipeline {
        do {
            return try Self.pipeline.get()
        } catch PipelineError.modelsMissing(let names) {
            throw XCTSkip("models not in the app: \(names)")
        }
    }

    private func frame(_ variable: String) throws -> CVPixelBuffer {
        guard let path = ProcessInfo.processInfo.environment[variable], !path.isEmpty else {
            throw XCTSkip("\(variable) not set")
        }
        let (_, buffer) = try XCTUnwrap(PixelBufferImage.load(path: path), "cannot read \(path)")
        return buffer
    }

    func testModelsLoadWithTheirClassNames() throws {
        let pipeline = try pipeline()
        XCTAssertEqual(pipeline.drone.side, 1280)
        XCTAssertEqual(pipeline.drone.names[0], "drone")
        XCTAssertEqual(pipeline.objects(.accurate).side, 640)
        XCTAssertEqual(pipeline.objects(.accurate).names.count, 80)
        XCTAssertEqual(pipeline.objects(.wide).side, 640)
        XCTAssertEqual(pipeline.objects(.wide).names.count, 365)
    }

    func testBothObjectModelsFindTheBusAndPeople() throws {
        let pipeline = try pipeline()
        let image = try frame("UAVD_TEST_OBJECTS_IMAGE")
        for object in ObjectModel.allCases {
            let boxes = try pipeline.objects(object).detect(image, minimumScore: 0.4)
            let labels = boxes.map(\.label)
            XCTAssertTrue(labels.contains("bus"), "\(object): \(labels)")
            XCTAssertGreaterThanOrEqual(labels.filter { $0 == "person" }.count, 3, "\(object): \(labels)")
            let bus = try XCTUnwrap(boxes.first { $0.label == "bus" })
            // Ultralytics' Python run of the same exports put the bus at about y 0.21–0.68.
            XCTAssertEqual(bus.rect.minY, 0.21, accuracy: 0.05, "\(object)")
            XCTAssertEqual(bus.rect.maxY, 0.68, accuracy: 0.05, "\(object)")
        }
    }

    func testTheObjectSettingPicksTheModel() throws {
        let pipeline = try pipeline()
        let image = try frame("UAVD_TEST_OBJECTS_IMAGE")
        defer {
            pipeline.setObjectModel(.accurate)
            pipeline.setObjectsEnabled(true)
        }
        let accurate = Set(pipeline.objects(.accurate).names.values)
        let wide = Set(pipeline.objects(.wide).names.values)

        pipeline.setObjectModel(.wide)
        let wideLabels = try pipeline.process(image).detections.filter { $0.kind == .object }.map(\.label)
        XCTAssertTrue(wideLabels.contains { !accurate.contains($0) }, "a kind only the wide model knows: \(wideLabels)")
        XCTAssertTrue(wideLabels.allSatisfy(wide.contains))

        pipeline.setObjectModel(.accurate)
        let accurateLabels = try pipeline.process(image).detections.filter { $0.kind == .object }.map(\.label)
        XCTAssertFalse(accurateLabels.isEmpty)
        XCTAssertTrue(accurateLabels.allSatisfy(accurate.contains), "\(accurateLabels)")

        pipeline.setObjectsEnabled(false)
        let result = try pipeline.process(image)
        XCTAssertFalse(result.detections.contains { $0.kind == .object })
        XCTAssertNil(result.everydayMilliseconds)
    }

    func testDroneModelRaisesADroneOnAnEvaluationFrame() throws {
        let pipeline = try pipeline()
        let result = try pipeline.process(try frame("UAVD_TEST_DRONE_IMAGE"))
        let drone = try XCTUnwrap(result.detections.first { $0.kind == .drone }, "\(result.detections)")
        XCTAssertGreaterThanOrEqual(drone.confidence, 0.4)
    }
}
