import XCTest
@testable import UAVDefenseMobile

final class GeometryTests: XCTestCase {
    func testPortraitCameraFrameInTheDroneModel() {
        let box = Letterbox(frame: CGSize(width: 1080, height: 1920), side: 960)
        XCTAssertEqual(box.content, CGSize(width: 540, height: 960))
        XCTAssertEqual(box.padLeft, 210)
        XCTAssertEqual(box.padTop, 0)
        XCTAssertEqual(box.padBottom, 0)
        // The content area is the whole frame.
        XCTAssertEqual(box.frameRect(x1: 210, y1: 0, x2: 750, y2: 960), CGRect(x: 0, y: 0, width: 1, height: 1))
    }

    func testLandscapeFrameInTheEverydayModel() throws {
        let box = Letterbox(frame: CGSize(width: 1920, height: 1080), side: 640)
        XCTAssertEqual(box.content, CGSize(width: 640, height: 360))
        XCTAssertEqual(box.padTop, 140)
        XCTAssertEqual(box.padBottom, 140)
        let rect = try XCTUnwrap(box.frameRect(x1: 320, y1: 140, x2: 480, y2: 320))
        XCTAssertEqual(rect.minX, 0.5, accuracy: 1e-6)
        XCTAssertEqual(rect.minY, 0, accuracy: 1e-6)
        XCTAssertEqual(rect.width, 0.25, accuracy: 1e-6)
        XCTAssertEqual(rect.height, 0.5, accuracy: 1e-6)
    }

    func testOddPaddingStillAddsUp() {
        let box = Letterbox(frame: CGSize(width: 100, height: 61), side: 64)
        XCTAssertEqual(box.content.height + box.padTop + box.padBottom, 64)
    }

    func testBoxesInThePaddingAreDroppedAndEdgesClipped() throws {
        let box = Letterbox(frame: CGSize(width: 1080, height: 1920), side: 960)
        XCTAssertNil(box.frameRect(x1: 0, y1: 100, x2: 200, y2: 200), "entirely in the left padding")
        let clipped = try XCTUnwrap(box.frameRect(x1: 100, y1: 100, x2: 480, y2: 200))
        XCTAssertEqual(clipped.minX, 0)
        XCTAssertEqual(clipped.width, 0.5, accuracy: 1e-6)
    }

    func testAspectFillCutsTheSidesOfATallFrame() {
        // A 1080×1920 frame on a 393×852 pt screen (iPhone 15 Pro) is scaled to the screen height.
        let fill = AspectFill(frame: CGSize(width: 1080, height: 1920), view: CGSize(width: 393, height: 852))
        let whole = fill.viewRect(CGRect(x: 0, y: 0, width: 1, height: 1))
        XCTAssertEqual(whole.height, 852, accuracy: 1e-6)
        XCTAssertEqual(whole.midX, 196.5, accuracy: 1e-6)
        XCTAssertLessThan(whole.minX, 0)
        let centre = fill.viewRect(CGRect(x: 0.5, y: 0.5, width: 0, height: 0))
        XCTAssertEqual(centre.origin.x, 196.5, accuracy: 1e-6)
        XCTAssertEqual(centre.origin.y, 426, accuracy: 1e-6)
    }

    func testIntersectionOverUnion() {
        let a = CGRect(x: 0, y: 0, width: 2, height: 2)
        XCTAssertEqual(a.iou(a), 1, accuracy: 1e-9)
        XCTAssertEqual(a.iou(CGRect(x: 1, y: 0, width: 2, height: 2)), 2.0 / 6.0, accuracy: 1e-9)
        XCTAssertEqual(a.iou(CGRect(x: 5, y: 5, width: 1, height: 1)), 0)
    }
}
