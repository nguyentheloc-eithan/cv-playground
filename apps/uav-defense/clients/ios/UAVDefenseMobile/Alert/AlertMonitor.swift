import Foundation

/// The red-warning states.
///
///     clear ──drone in a frame──▶ suspected ──drone held for ½ s──▶ ALERT (siren)
///       ▲                            │                               │        │
///       └──no drone for 1 s──────────┘           you tap Acknowledge │        │ no drone for 5 s
///       ▲                                                            ▼        ▼
///       └──no drone for 3 s── acknowledged (silent) ◀──    out of view (silent, banner until you dismiss it)
///
/// Only frames taken while the phone is held steady count: a moving phone gives blurred frames and false boxes.
enum AlertState: Equatable, Sendable {
    case clear
    case suspected
    /// A confirmed drone. The siren sounds.
    case alert(since: Date)
    /// You tapped Acknowledge: silent, clears 3 s after the last sighting.
    case acknowledged(since: Date, at: Date)
    /// The drone left the view before anyone acknowledged it: silent, the banner stays until dismissed.
    case outOfView(since: Date, lastSeen: Date)
}

struct AlertMonitor: Sendable {
    /// Recent frames looked at, in seconds. At least `minimumFrames` frames are kept when frames are slow.
    var window: TimeInterval = 1.0
    var minimumFrames = 5
    /// Frames older than this are always forgotten.
    var memory: TimeInterval = 3.0
    /// To raise the alarm, drone frames must cover at least this long...
    var holdTime: TimeInterval = 0.5
    /// ...be at least this share of the recent frames...
    var requiredShare = 0.5
    /// ...and number at least this many.
    var requiredFrames = 3
    /// The siren stops this long after the last sighting if nobody acknowledged it.
    var silenceAfter: TimeInterval = 5
    /// An acknowledged alert clears this long after the last sighting.
    var clearAfter: TimeInterval = 3

    private(set) var state: AlertState = .clear
    private(set) var lastDroneAt: Date?
    private var frames: [(time: Date, drone: Bool)] = []

    /// Feeds one processed frame. `droneSeen`: a drone at or above the confidence threshold.
    /// `steady`: the phone was not moving fast; frames taken while moving are ignored.
    @discardableResult
    mutating func update(droneSeen: Bool, steady: Bool = true, at now: Date) -> AlertState {
        if steady {
            frames.append((now, droneSeen))
            if droneSeen { lastDroneAt = now }
        }
        while let first = frames.first {
            let age = now.timeIntervalSince(first.time)
            guard age > memory || (age > window && frames.count > minimumFrames) else { break }
            frames.removeFirst()
        }

        let confirmed = isConfirmed
        let hits = frames.filter(\.drone).count
        let sinceLastDrone = lastDroneAt.map { now.timeIntervalSince($0) } ?? .infinity

        switch state {
        case .clear, .suspected:
            state = confirmed ? .alert(since: now) : hits > 0 ? .suspected : .clear
        case .alert(let since):
            if sinceLastDrone >= silenceAfter, let last = lastDroneAt {
                state = .outOfView(since: since, lastSeen: last)
            }
        case .acknowledged:
            if sinceLastDrone >= clearAfter {
                state = .clear
                frames.removeAll()
            }
        case .outOfView:
            if confirmed { state = .alert(since: now) }
        }
        return state
    }

    private var isConfirmed: Bool {
        let hits = frames.filter(\.drone)
        guard hits.count >= requiredFrames,
              Double(hits.count) >= requiredShare * Double(frames.count),
              let first = hits.first?.time, let last = hits.last?.time
        else { return false }
        return last.timeIntervalSince(first) >= holdTime
    }

    /// Silences a raised alert. It clears `clearAfter` seconds after the last sighting.
    mutating func acknowledge(at now: Date) {
        if case .alert(let since) = state {
            state = .acknowledged(since: since, at: now)
        }
    }

    /// Closes the "out of view" banner.
    mutating func dismiss() {
        if case .outOfView = state {
            state = .clear
            frames.removeAll()
        }
    }

    /// Forgets everything: the app left the screen.
    mutating func reset() {
        state = .clear
        frames.removeAll()
        lastDroneAt = nil
    }
}
