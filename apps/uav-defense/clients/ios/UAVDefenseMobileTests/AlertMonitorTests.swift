import XCTest
@testable import UAVDefenseMobile

final class AlertMonitorTests: XCTestCase {
    private let start = Date(timeIntervalSinceReferenceDate: 1_000_000)

    private func time(_ seconds: Double) -> Date { start.addingTimeInterval(seconds) }

    /// Feeds frames at `fps` starting at `from` seconds; returns each state with its time.
    @discardableResult
    private func feed(
        _ monitor: inout AlertMonitor, _ frames: [Bool], fps: Double = 30, from: Double = 0, steady: Bool = true
    ) -> [(t: Double, state: AlertState)] {
        frames.enumerated().map { index, seen in
            let t = from + Double(index) / fps
            return (t, monitor.update(droneSeen: seen, steady: steady, at: time(t)))
        }
    }

    private func isAlert(_ state: AlertState) -> Bool {
        if case .alert = state { true } else { false }
    }

    func testShortBurstWhileScanningDoesNotAlert() {
        // 0.2 s of false drone boxes, like a few blurred frames, then nothing.
        var monitor = AlertMonitor()
        let states = feed(&monitor, Array(repeating: true, count: 6) + Array(repeating: false, count: 45))
        XCTAssertFalse(states.contains { isAlert($0.state) })
        XCTAssertEqual(states[5].state, .suspected)
        XCTAssertEqual(states.last?.state, .clear, "no drone for over a second")
    }

    func testDroneHeldForHalfASecondAlerts() {
        var monitor = AlertMonitor()
        let states = feed(&monitor, Array(repeating: true, count: 20))
        XCTAssertEqual(states[14].state, .suspected, "0.47 s")
        XCTAssertEqual(states[15].state, .alert(since: time(0.5)))
    }

    func testFlickeringRealDroneStillAlerts() {
        // The model finds a real drone in 2 of every 3 frames.
        var monitor = AlertMonitor()
        let states = feed(&monitor, (0..<45).map { $0 % 3 != 2 })
        let first = states.first { isAlert($0.state) }
        XCTAssertNotNil(first)
        XCTAssertLessThan(first?.t ?? 99, 1.0)
    }

    func testScatteredFalseBoxesNeverAlert() {
        // A false drone in 1 of every 4 frames for 5 seconds.
        var monitor = AlertMonitor()
        let states = feed(&monitor, (0..<150).map { $0 % 4 == 0 })
        XCTAssertFalse(states.contains { isAlert($0.state) })
    }

    func testFramesWhileMovingDoNotCount() {
        var monitor = AlertMonitor()
        let moving = feed(&monitor, Array(repeating: true, count: 60), steady: false)
        XCTAssertTrue(moving.allSatisfy { $0.state == .clear }, "2 s of drone boxes while waving the phone")
        let steady = feed(&monitor, Array(repeating: true, count: 20), from: 2)
        XCTAssertEqual(steady[14].state, .suspected)
        XCTAssertEqual(steady[15].state, .alert(since: time(2.5)), "needs half a second of steady frames")
    }

    func testSlowFramesStillAlert() {
        // 2 frames a second: the last 5 frames are kept even though they span more than a second.
        var monitor = AlertMonitor()
        let states = feed(&monitor, [true, true, true], fps: 2)
        XCTAssertEqual(states[1].state, .suspected)
        XCTAssertEqual(states[2].state, .alert(since: time(1.0)))
    }

    func testSirenStopsFiveSecondsAfterTheDroneLeaves() {
        var monitor = AlertMonitor()
        feed(&monitor, Array(repeating: true, count: 16))
        let since = time(0.5)
        let lastSeen = time(15.0 / 30)
        monitor.update(droneSeen: false, at: lastSeen.addingTimeInterval(4.9))
        XCTAssertEqual(monitor.state, .alert(since: since))
        monitor.update(droneSeen: false, at: lastSeen.addingTimeInterval(5.0))
        XCTAssertEqual(monitor.state, .outOfView(since: since, lastSeen: lastSeen))
    }

    func testOutOfViewSoundsAgainWhenTheDroneComesBack() {
        var monitor = AlertMonitor()
        feed(&monitor, Array(repeating: true, count: 16))
        feed(&monitor, Array(repeating: false, count: 180), from: 1)
        guard case .outOfView = monitor.state else { return XCTFail("\(monitor.state)") }
        let back = feed(&monitor, Array(repeating: true, count: 16), from: 10)
        guard case .outOfView = back[14].state else { return XCTFail("silent until confirmed again: \(back[14].state)") }
        XCTAssertEqual(back[15].state, .alert(since: time(10.5)))
    }

    func testDismissClosesOutOfView() {
        var monitor = AlertMonitor()
        feed(&monitor, Array(repeating: true, count: 16))
        feed(&monitor, Array(repeating: false, count: 180), from: 1)
        monitor.dismiss()
        XCTAssertEqual(monitor.state, .clear)
    }

    func testAcknowledgedClearsThreeSecondsAfterLastSighting() {
        var monitor = AlertMonitor()
        feed(&monitor, Array(repeating: true, count: 16))
        let since = time(0.5)
        monitor.acknowledge(at: time(1))
        XCTAssertEqual(monitor.state, .acknowledged(since: since, at: time(1)))

        // Still seen at 2.0 s, so the 3 s count starts from there.
        monitor.update(droneSeen: true, at: time(2))
        monitor.update(droneSeen: false, at: time(4.9))
        XCTAssertEqual(monitor.state, .acknowledged(since: since, at: time(1)))
        monitor.update(droneSeen: false, at: time(5.0))
        XCTAssertEqual(monitor.state, .clear)
    }

    func testAcknowledgeOnlyActsOnARaisedAlert() {
        var monitor = AlertMonitor()
        monitor.update(droneSeen: true, at: start)
        monitor.acknowledge(at: start)
        XCTAssertEqual(monitor.state, .suspected)
    }

    func testResetForgetsTheAlertAndOldFrames() {
        var monitor = AlertMonitor()
        feed(&monitor, Array(repeating: true, count: 16))
        monitor.reset()
        XCTAssertEqual(monitor.state, .clear)
        XCTAssertNil(monitor.lastDroneAt)
        XCTAssertEqual(monitor.update(droneSeen: true, at: time(0.6)), .suspected, "old frames do not count")
    }
}
