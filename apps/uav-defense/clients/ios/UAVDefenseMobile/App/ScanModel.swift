import AVFoundation
import Observation
import os
import UIKit

/// The scanning screen's state: loads the models, runs the camera, keeps the latest boxes and the alert.
@MainActor
@Observable
final class ScanModel {
    enum Phase: Equatable {
        case loading
        case running
        case cameraDenied
        case failed(String)
    }

    struct ModelInfo: Equatable {
        let name: String
        let side: Int
        let classes: Int
    }

    private enum Key {
        static let confidence = "confidence"
        static let showEveryday = "showEveryday"
        static let objectModel = "objectModel"
        static let soundOn = "soundOn"
        static let zoom = "zoom"
    }

    private(set) var phase: Phase = .loading
    private(set) var detections: [Detection] = []
    private(set) var frameSize = CGSize(width: 1080, height: 1920)
    private(set) var alert: AlertState = .clear
    private(set) var lastDroneAt: Date?
    private(set) var framesPerSecond: Double = 0
    private(set) var droneMilliseconds: Double = 0
    private(set) var everydayMilliseconds: Double?
    private(set) var models: [ModelInfo] = []
    /// How many kinds of objects each object model knows, once loaded.
    private(set) var objectKinds: [ObjectModel: Int] = [:]
    /// Set when a debug build is fed a still image instead of the camera.
    private(set) var stillImage: UIImage?

    /// Boxes below this are hidden, and a drone must reach it to count towards the alarm.
    var confidence: Double = UserDefaults.standard.object(forKey: Key.confidence) as? Double ?? 0.40 {
        didSet { UserDefaults.standard.set(confidence, forKey: Key.confidence) }
    }
    var showEveryday: Bool = UserDefaults.standard.object(forKey: Key.showEveryday) as? Bool ?? true {
        didSet {
            UserDefaults.standard.set(showEveryday, forKey: Key.showEveryday)
            pipeline?.setObjectsEnabled(showEveryday)
        }
    }
    var objectModel: ObjectModel =
        UserDefaults.standard.string(forKey: Key.objectModel).flatMap(ObjectModel.init(rawValue:)) ?? .accurate {
        didSet {
            UserDefaults.standard.set(objectModel.rawValue, forKey: Key.objectModel)
            pipeline?.setObjectModel(objectModel)
        }
    }
    var soundOn: Bool = UserDefaults.standard.object(forKey: Key.soundOn) as? Bool ?? true {
        didSet {
            UserDefaults.standard.set(soundOn, forKey: Key.soundOn)
            alarm.setSound(soundOn)
        }
    }
    var zoom: Double = UserDefaults.standard.object(forKey: Key.zoom) as? Double ?? 1 {
        didSet {
            UserDefaults.standard.set(zoom, forKey: Key.zoom)
            camera.setZoom(zoom)
        }
    }

    /// The phone is turning fast: frames are not counted towards the alarm.
    private(set) var isMoving = false

    let camera = CameraSource()
    private let alarm = AlarmPlayer()
    private let motion = MotionGate()
    @ObservationIgnored private var pipeline: DetectionPipeline?
    @ObservationIgnored private var monitor = AlertMonitor()
    @ObservationIgnored private var lastFrameAt: Date?
    @ObservationIgnored private var started = false
    /// False while the app is not on screen. Results that arrive then are dropped.
    @ObservationIgnored private var scanning = false
    @ObservationIgnored private var onFrame: (@Sendable (CVPixelBuffer) -> Void)?
    #if DEBUG
    @ObservationIgnored private var still: StillImageSource?
    #endif

    nonisolated private static let log = Logger(subsystem: "uavdefense.mobile", category: "scan")

    var visibleDetections: [Detection] {
        let threshold = Float(confidence)
        return detections.filter { $0.confidence >= threshold && (showEveryday || $0.kind != .object) }
    }

    /// The most confident drone on screen now.
    var strongestDrone: Detection? {
        visibleDetections.filter { $0.kind == .drone }.max { $0.confidence < $1.confidence }
    }

    var isRunning: Bool { phase == .running }

    /// Loads the models and starts the camera. Called again when the app returns to the foreground.
    func start() async {
        if started {
            resume()
            return
        }
        started = true
        phase = .loading

        let loaded = await Task.detached(priority: .userInitiated) {
            Result { try DetectionPipeline.loadFromBundle() }
        }.value
        let pipeline: DetectionPipeline
        switch loaded {
        case .success(let ready): pipeline = ready
        case .failure(let error):
            phase = .failed(error.localizedDescription)
            return
        }
        pipeline.setObjectsEnabled(showEveryday)
        pipeline.setObjectModel(objectModel)
        self.pipeline = pipeline
        models = [ModelInfo(name: "Drone", side: pipeline.drone.side, classes: pipeline.drone.names.count)]
        for object in ObjectModel.allCases {
            let detector = pipeline.objects(object)
            models.append(ModelInfo(name: "Objects, \(object.title.lowercased())", side: detector.side, classes: detector.names.count))
            objectKinds[object] = detector.names.count
        }
        let onFrame = Self.frameHandler(pipeline: pipeline, model: self)
        self.onFrame = onFrame

        #if DEBUG
        if let still = StillImageSource.fromLaunchArguments() {
            self.still = still
            stillImage = still.image
            still.onImage = { [weak self] image in Task { @MainActor in self?.stillImage = image } }
            phase = .running
            resume()
            return
        }
        #endif

        guard CameraSource.isAvailable else {
            phase = .failed(CameraSource.Failure.noCamera.localizedDescription)
            return
        }
        guard await CameraSource.requestAccess() else {
            phase = .cameraDenied
            return
        }
        do {
            try await camera.configure(onFrame: onFrame)
        } catch {
            phase = .failed(error.localizedDescription)
            return
        }
        camera.setZoom(zoom)
        phase = .running
        resume()
    }

    /// The app left the screen (home screen, app switcher, Control Center, locked): stop scanning, stop the
    /// alarm and forget the alert. Scanning starts fresh when the app is back.
    func pause() {
        // iOS reports leaving the app in two steps (inactive, then background); log the first only.
        if scanning { Self.log.notice("scan paused") }
        scanning = false
        camera.stop()
        #if DEBUG
        still?.stop()
        #endif
        motion.stop()
        alarm.stop()
        monitor.reset()
        alert = .clear
        lastDroneAt = nil
        detections = []
        isMoving = false
        framesPerSecond = 0
        lastFrameAt = nil
        UIApplication.shared.isIdleTimerDisabled = false
    }

    private func resume() {
        guard phase == .running, !scanning, let onFrame else { return }
        Self.log.notice("scan resumed")
        scanning = true
        #if DEBUG
        if let still {
            still.start(onFrame: onFrame)
            return
        }
        #endif
        motion.start()
        camera.start()
        UIApplication.shared.isIdleTimerDisabled = true
    }

    func acknowledge() {
        monitor.acknowledge(at: Date())
        alert = monitor.state
        alarm.stop()
    }

    /// Closes the "drone out of view" banner.
    func dismiss() {
        monitor.dismiss()
        alert = monitor.state
    }

    func handle(_ result: FrameResult) {
        guard scanning else { return }
        if let last = lastFrameAt {
            let gap = result.time.timeIntervalSince(last)
            if gap > 0 {
                framesPerSecond = framesPerSecond == 0 ? 1 / gap : framesPerSecond * 0.9 + 0.1 / gap
            }
        }
        lastFrameAt = result.time
        detections = result.detections
        frameSize = result.frameSize
        droneMilliseconds = result.droneMilliseconds
        everydayMilliseconds = result.everydayMilliseconds

        let threshold = Float(confidence)
        let droneSeen = result.detections.contains { $0.kind == .drone && $0.confidence >= threshold }
        isMoving = motion.isMoving
        let before = monitor.state
        let now = monitor.update(droneSeen: droneSeen, steady: !isMoving, at: result.time)
        lastDroneAt = monitor.lastDroneAt
        if now != before {
            if case .alert = now {
                alarm.start(sound: soundOn)
                Self.log.notice("drone alert raised")
            } else if case .alert = before {
                alarm.stop()
            }
        }
        alert = now
    }

    /// Runs on the frame queue: detect, then hand the result to the main actor.
    nonisolated private static func frameHandler(pipeline: DetectionPipeline, model: ScanModel) -> @Sendable (CVPixelBuffer) -> Void {
        { [weak model] buffer in
            do {
                let result = try pipeline.process(buffer)
                Task { @MainActor in model?.handle(result) }
            } catch {
                log.error("frame skipped: \(error.localizedDescription, privacy: .public)")
            }
        }
    }
}
