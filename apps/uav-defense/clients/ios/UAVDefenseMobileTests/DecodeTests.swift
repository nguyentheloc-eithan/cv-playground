import CoreML
import XCTest
@testable import UAVDefenseMobile

final class DecodeTests: XCTestCase {
    func testParsesUltralyticsNames() {
        XCTAssertEqual(
            YOLODetector.parseNames("{0: 'drone', 1: 'bird', 2: 'airplane', 3: 'helicopter'}"),
            [0: "drone", 1: "bird", 2: "airplane", 3: "helicopter"]
        )
        let coco = YOLODetector.parseNames("{0: 'person', 9: 'traffic light', 67: 'cell phone'}")
        XCTAssertEqual(coco[9], "traffic light")
        XCTAssertEqual(coco[67], "cell phone")
        XCTAssertTrue(YOLODetector.parseNames("").isEmpty)
    }

    /// Rows are x1, y1, x2, y2, score, class in model-input pixels.
    private func output(_ rows: [[Float]], type: MLMultiArrayDataType) throws -> MLMultiArray {
        let array = try MLMultiArray(shape: [1, NSNumber(value: rows.count), 6], dataType: type)
        for (r, row) in rows.enumerated() {
            for (c, value) in row.enumerated() {
                array[[0, NSNumber(value: r), NSNumber(value: c)]] = NSNumber(value: value)
            }
        }
        return array
    }

    func testDecodeKeepsScoresAboveTheFloorAndMapsToTheFrame() throws {
        let letterbox = Letterbox(frame: CGSize(width: 1080, height: 1920), side: 960)
        for type in [MLMultiArrayDataType.float32, .float16] {
            let array = try output([
                [210, 0, 480, 480, 0.90, 0],   // left half of the top half
                [400, 400, 500, 500, 0.30, 2], // kept: above the 0.15 floor
                [400, 400, 500, 500, 0.10, 1], // dropped: below the floor
                [0, 0, 100, 100, 0.95, 3],     // dropped: inside the padding
            ], type: type)
            let boxes = YOLODetector.decode(array, letterbox: letterbox, minimumScore: 0.15)
            XCTAssertEqual(boxes.map(\.classIndex), [0, 2], "\(type.rawValue)")
            XCTAssertEqual(boxes[0].score, 0.90, accuracy: 1e-3)
            XCTAssertEqual(boxes[0].rect.minX, 0, accuracy: 1e-3)
            XCTAssertEqual(boxes[0].rect.width, 0.5, accuracy: 1e-3)
            XCTAssertEqual(boxes[0].rect.height, 0.5, accuracy: 1e-3)
        }
    }

    func testMergeSortsKindsAndHidesDoubleBoxes() {
        let sky = CGRect(x: 0.1, y: 0.1, width: 0.2, height: 0.2)
        let table = CGRect(x: 0.5, y: 0.7, width: 0.2, height: 0.1)
        let detections = DetectionPipeline.merge(
            droneModel: [
                ModelBox(classIndex: 0, label: "drone", score: 0.8, rect: sky),
                ModelBox(classIndex: 1, label: "bird", score: 0.5, rect: CGRect(x: 0.6, y: 0.1, width: 0.1, height: 0.1)),
            ],
            everydayModel: [
                ModelBox(classIndex: 33, label: "kite", score: 0.6, rect: sky.insetBy(dx: 0.01, dy: 0.01)),
                ModelBox(classIndex: 41, label: "cup", score: 0.7, rect: table),
            ]
        )
        XCTAssertEqual(detections.map(\.label), ["drone", "bird", "cup"], "the kite on the drone is hidden")
        XCTAssertEqual(detections.map(\.kind), [.drone, .aerial, .object])
        XCTAssertEqual(detections.map(\.id), [0, 1, 2])
    }

    func testAGroundObjectCancelsADroneBoxOnTheSameSpot() {
        let spot = CGRect(x: 0.2, y: 0.5, width: 0.3, height: 0.1)
        let detections = DetectionPipeline.merge(
            droneModel: [ModelBox(classIndex: 0, label: "drone", score: 0.45, rect: spot)],
            everydayModel: [ModelBox(classIndex: 66, label: "keyboard", score: 0.8, rect: spot.insetBy(dx: 0.01, dy: 0.005))]
        )
        XCTAssertEqual(detections.map(\.label), ["keyboard"], "a keyboard the drone model mistook for a drone")
        XCTAssertEqual(detections.map(\.kind), [.object])
    }

    func testSkyLookalikesAndWeakGuessesNeverCancelADrone() {
        let spot = CGRect(x: 0.4, y: 0.2, width: 0.1, height: 0.06)
        let detections = DetectionPipeline.merge(
            droneModel: [ModelBox(classIndex: 0, label: "drone", score: 0.6, rect: spot)],
            everydayModel: [
                ModelBox(classIndex: 4, label: "airplane", score: 0.9, rect: spot),   // COCO has no drone class
                ModelBox(classIndex: 58, label: "wild bird", score: 0.8, rect: spot), // nor has Objects365
                ModelBox(classIndex: 67, label: "cell phone", score: 0.3, rect: spot), // less sure than the drone model
            ]
        )
        XCTAssertEqual(detections.map(\.label), ["drone"])
    }

    func testADroneOnALaptopScreenIsKept() {
        // The drone fills a small part of the laptop box, so the boxes barely overlap.
        let detections = DetectionPipeline.merge(
            droneModel: [ModelBox(classIndex: 0, label: "drone", score: 0.7, rect: CGRect(x: 0.45, y: 0.4, width: 0.08, height: 0.05))],
            everydayModel: [ModelBox(classIndex: 63, label: "laptop", score: 0.9, rect: CGRect(x: 0.1, y: 0.2, width: 0.8, height: 0.6))]
        )
        XCTAssertEqual(detections.map(\.label), ["drone", "laptop"])
    }

    func testSirenIsAValidWaveFile() {
        let wav = AlarmPlayer.sirenWAV(sampleRate: 8_000)
        XCTAssertEqual(String(decoding: wav.prefix(4), as: UTF8.self), "RIFF")
        XCTAssertEqual(wav.count, 44 + 8_000 * 2)
    }
}
