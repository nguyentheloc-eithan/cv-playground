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
        XCTAssertEqual(pipeline.drone.side, 960)
        XCTAssertEqual(pipeline.drone.names[0], "drone")
        XCTAssertEqual(pipeline.everyday.side, 640)
        XCTAssertEqual(pipeline.everyday.names.count, 80)
    }

    func testEverydayModelFindsTheBusAndPeople() throws {
        let pipeline = try pipeline()
        let boxes = try pipeline.everyday.detect(try frame("UAVD_TEST_OBJECTS_IMAGE"), minimumScore: 0.4)
        let labels = boxes.map(\.label)
        XCTAssertTrue(labels.contains("bus"), "\(labels)")
        XCTAssertGreaterThanOrEqual(labels.filter { $0 == "person" }.count, 3, "\(labels)")
        let bus = try XCTUnwrap(boxes.first { $0.label == "bus" })
        // Ultralytics' Python run of the same export put the bus at about x 0.01–1.0, y 0.21–0.70.
        XCTAssertEqual(bus.rect.minY, 0.21, accuracy: 0.05)
        XCTAssertEqual(bus.rect.maxY, 0.70, accuracy: 0.05)
    }

    func testDroneModelRaisesADroneOnAnEvaluationFrame() throws {
        let pipeline = try pipeline()
        let result = try pipeline.process(try frame("UAVD_TEST_DRONE_IMAGE"))
        let drone = try XCTUnwrap(result.detections.first { $0.kind == .drone }, "\(result.detections)")
        XCTAssertGreaterThanOrEqual(drone.confidence, 0.4)
    }
}
