import AVFoundation
import UIKit

/// The alarm while an alert is raised: a two-tone siren on a loop and a strong vibration every second.
/// The siren uses the playback audio category, so it sounds even in Silent mode.
@MainActor
final class AlarmPlayer {
    private let siren = Siren()
    private var vibration: Task<Void, Never>?
    private let haptics = UINotificationFeedbackGenerator()

    var isRinging: Bool { vibration != nil }

    func start(sound: Bool) {
        if vibration == nil {
            vibration = Task { [haptics] in
                while !Task.isCancelled {
                    haptics.notificationOccurred(.error)
                    try? await Task.sleep(for: .seconds(1))
                }
            }
        }
        setSound(sound)
    }

    func setSound(_ on: Bool) {
        if on && isRinging {
            siren.play()
        } else {
            siren.stop()
        }
    }

    func stop() {
        vibration?.cancel()
        vibration = nil
        siren.stop()
    }

    /// One second of 16-bit mono PCM: 960 Hz then 720 Hz, with short fades so the loop does not click.
    nonisolated static func sirenWAV(sampleRate: Int = 44_100) -> Data {
        let count = sampleRate
        let fade = sampleRate / 200
        var samples = [Int16](repeating: 0, count: count)
        for i in 0..<count {
            let half = i < count / 2
            let frequency = half ? 960.0 : 720.0
            let position = half ? i : i - count / 2
            let edge = min(position, count / 2 - position)
            let envelope = min(1, Double(edge) / Double(fade))
            let value = sin(2 * .pi * frequency * Double(i) / Double(sampleRate)) * 0.6 * envelope
            samples[i] = Int16(value * Double(Int16.max))
        }

        var data = Data()
        func append<T: FixedWidthInteger>(_ value: T) { withUnsafeBytes(of: value.littleEndian) { data.append(contentsOf: $0) } }
        let payload = count * 2
        data.append(contentsOf: Array("RIFF".utf8)); append(UInt32(36 + payload))
        data.append(contentsOf: Array("WAVE".utf8))
        data.append(contentsOf: Array("fmt ".utf8)); append(UInt32(16)); append(UInt16(1)); append(UInt16(1))
        append(UInt32(sampleRate)); append(UInt32(sampleRate * 2)); append(UInt16(2)); append(UInt16(16))
        data.append(contentsOf: Array("data".utf8)); append(UInt32(payload))
        for sample in samples { append(sample) }
        return data
    }
}

/// The siren's audio, on its own serial queue: turning the audio session on or off can block for a while, which
/// would freeze the screen on the main thread. The session is turned off only if the siren turned it on, so leaving
/// the app without an alarm touches no audio at all. Calls run in the order made.
private final class Siren: @unchecked Sendable {
    private let queue = DispatchQueue(label: "uavdefense.mobile.siren", qos: .userInitiated)
    // Touched only on `queue`.
    private var player: AVAudioPlayer?
    private var sessionActive = false

    func play() {
        queue.async { [self] in
            if !sessionActive {
                let session = AVAudioSession.sharedInstance()
                try? session.setCategory(.playback, options: [.duckOthers])
                sessionActive = (try? session.setActive(true)) != nil
            }
            if player == nil {
                player = try? AVAudioPlayer(data: AlarmPlayer.sirenWAV())
                player?.numberOfLoops = -1
                player?.volume = 1
            }
            player?.play()
        }
    }

    func stop() {
        queue.async { [self] in
            player?.stop()
            player?.currentTime = 0
            if sessionActive {
                try? AVAudioSession.sharedInstance().setActive(false, options: [.notifyOthersOnDeactivation])
                sessionActive = false
            }
        }
    }
}
