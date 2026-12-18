import SwiftUI

/// The only screen: camera, boxes, red warning, and the controls.
struct ScanView: View {
    @State private var model = ScanModel()
    @State private var showSettings = false
    @Environment(\.scenePhase) private var scenePhase

    var body: some View {
        ZStack {
            Color.black.ignoresSafeArea()
            preview.ignoresSafeArea()
            DetectionOverlay(detections: model.visibleDetections, frameSize: model.frameSize)
                .ignoresSafeArea()
            AlertBorder(state: model.alert)
                .ignoresSafeArea()
            VStack(spacing: 8) {
                StatusStrip(model: model)
                AlertBanner(
                    state: model.alert,
                    drone: model.strongestDrone,
                    lastDroneAt: model.lastDroneAt,
                    acknowledge: model.acknowledge,
                    dismiss: model.dismiss
                )
                Spacer()
                ControlBar(model: model, showSettings: $showSettings)
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 8)
            PhaseOverlay(phase: model.phase)
        }
        .task { await model.start() }
        .onChange(of: scenePhase) { _, phase in
            // Anything that takes the screen away (home screen, app switcher, Control Center, lock) stops the
            // scan and the alarm. Coming back starts a fresh scan.
            switch phase {
            case .active: Task { await model.start() }
            default: model.pause()
            }
        }
        .sheet(isPresented: $showSettings) {
            SettingsSheet(model: model)
                .presentationDetents([.medium, .large])
        }
        .preferredColorScheme(.dark)
    }

    @ViewBuilder private var preview: some View {
        if let image = model.stillImage {
            GeometryReader { geometry in
                Image(uiImage: image)
                    .resizable()
                    .scaledToFill()
                    .frame(width: geometry.size.width, height: geometry.size.height)
                    .clipped()
            }
        } else if model.isRunning {
            CameraPreview(session: model.camera.session)
        }
    }
}
