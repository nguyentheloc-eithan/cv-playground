import SwiftUI

/// Top strip: alert state, then speed. Fixed position so it can be read at a glance.
struct StatusStrip: View {
    let model: ScanModel

    var body: some View {
        HStack(spacing: 8) {
            stateChip
            Spacer(minLength: 8)
            if model.isRunning && model.isMoving {
                Label("Hold steady", systemImage: "hand.raised.fill")
                    .font(.caption.weight(.semibold))
                    .padding(.horizontal, 8)
                    .padding(.vertical, 4)
                    .foregroundStyle(.black)
                    .background(Color.yellow, in: Capsule())
                    .accessibilityLabel("Phone moving, drone alarm paused. Hold steady.")
            } else if model.isRunning {
                Text(speed)
                    .font(.caption.weight(.medium))
                    .monospacedDigit()
                    .padding(.horizontal, 8)
                    .padding(.vertical, 4)
                    .background(.ultraThinMaterial, in: Capsule())
            }
        }
    }

    private var speed: String {
        var text = "\(Int(model.framesPerSecond.rounded())) fps · drone \(Int(model.droneMilliseconds.rounded())) ms"
        if let everyday = model.everydayMilliseconds, model.showEveryday {
            text += " · objects \(Int(everyday.rounded())) ms"
        }
        return text
    }

    private var stateChip: some View {
        let (title, icon, color): (String, String, Color) = switch model.alert {
        case .clear: ("Clear", "checkmark.shield.fill", .green)
        case .suspected: ("Possible drone", "eye.fill", .orange)
        case .alert: ("ALERT", "exclamationmark.triangle.fill", .red)
        case .acknowledged: ("Acknowledged", "bell.slash.fill", .red)
        case .outOfView: ("Drone gone", "eye.slash.fill", .red)
        }
        return Label(title, systemImage: icon)
            .font(.subheadline.weight(.semibold))
            .padding(.horizontal, 12)
            .padding(.vertical, 6)
            .foregroundStyle(color == .orange ? .black : .white)
            .background(color.opacity(model.alert == .clear ? 0.75 : 1), in: Capsule())
            .accessibilityLabel("Status: \(title)")
    }
}

/// Bottom bar: what is on screen, zoom, objects on/off, settings.
struct ControlBar: View {
    @Bindable var model: ScanModel
    @Binding var showSettings: Bool

    var body: some View {
        VStack(spacing: 8) {
            if model.isRunning {
                Text(counts)
                    .font(.footnote.weight(.medium))
                    .monospacedDigit()
                    .padding(.horizontal, 12)
                    .padding(.vertical, 4)
                    .background(.ultraThinMaterial, in: Capsule())
            }
            HStack(spacing: 12) {
                Button {
                    model.zoom = model.zoom > 1 ? 1 : 2
                } label: {
                    Text(model.zoom > 1 ? "2×" : "1×")
                        .font(.headline)
                        .frame(width: 52, height: 44)
                }
                .accessibilityLabel("Zoom \(model.zoom > 1 ? "2 times" : "1 times"), tap to change")

                Button {
                    model.showEveryday.toggle()
                } label: {
                    Label("Objects", systemImage: model.showEveryday ? "cube.fill" : "cube")
                        .font(.subheadline.weight(.semibold))
                        .frame(height: 44)
                        .padding(.horizontal, 12)
                }
                .accessibilityValue(model.showEveryday ? "on" : "off")

                Spacer(minLength: 0)

                Text("≥ \(Int((model.confidence * 100).rounded()))%")
                    .font(.subheadline.weight(.semibold))
                    .monospacedDigit()
                    .accessibilityLabel("Confidence threshold \(Int((model.confidence * 100).rounded())) percent")

                Button {
                    showSettings = true
                } label: {
                    Image(systemName: "slider.horizontal.3")
                        .font(.title3)
                        .frame(width: 44, height: 44)
                }
                .accessibilityLabel("Settings")
            }
            .padding(.horizontal, 8)
            .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 12))
            .buttonStyle(.plain)
        }
    }

    private var counts: String {
        let shown = model.visibleDetections
        let drones = shown.filter { $0.kind == .drone }.count
        let others = shown.count - drones
        return "\(drones) drone\(drones == 1 ? "" : "s") · \(others) other object\(others == 1 ? "" : "s")"
    }
}

/// Loading, permission and error states, over the camera area.
struct PhaseOverlay: View {
    let phase: ScanModel.Phase
    @Environment(\.openURL) private var openURL

    var body: some View {
        switch phase {
        case .running:
            EmptyView()
        case .loading:
            card {
                ProgressView().controlSize(.large)
                Text("Loading models…").font(.headline)
                Text("The first launch after an install takes longer while iOS prepares the models.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
        case .cameraDenied:
            card {
                Image(systemName: "camera.fill").font(.largeTitle)
                Text("Camera access is off").font(.headline)
                Text("UAV Defense needs the camera to scan for drones. Video stays on this iPhone.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
                Button("Open Settings") {
                    if let url = URL(string: UIApplication.openSettingsURLString) { openURL(url) }
                }
                .buttonStyle(.borderedProminent)
            }
        case .failed(let reason):
            card {
                Image(systemName: "exclamationmark.octagon.fill").font(.largeTitle).foregroundStyle(.orange)
                Text("Cannot scan").font(.headline)
                Text(reason)
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
        }
    }

    private func card<Content: View>(@ViewBuilder _ content: () -> Content) -> some View {
        VStack(spacing: 12, content: content)
            .multilineTextAlignment(.center)
            .padding(24)
            .frame(maxWidth: 340)
            .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 16))
            .padding(24)
    }
}

struct SettingsSheet: View {
    @Bindable var model: ScanModel
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    VStack(alignment: .leading, spacing: 8) {
                        HStack {
                            Text("Confidence")
                            Spacer()
                            Text("\(Int((model.confidence * 100).rounded()))%").monospacedDigit()
                        }
                        Slider(value: $model.confidence, in: 0.15...0.80, step: 0.05)
                            .accessibilityLabel("Confidence threshold")
                    }
                } header: {
                    Text("Detection")
                } footer: {
                    Text("Boxes below this are hidden. The alarm needs a drone above it for about half a second, with the phone held steady. 40% is the tested default.")
                }

                Section {
                    Toggle("Everyday objects", isOn: $model.showEveryday)
                    Picker("Object model", selection: $model.objectModel) {
                        ForEach(ObjectModel.allCases) { object in
                            Text(objectLabel(object)).tag(object)
                        }
                    }
                    .disabled(!model.showEveryday)
                    Picker("Zoom", selection: $model.zoom) {
                        Text("1×").tag(1.0)
                        Text("2×").tag(2.0)
                    }
                    .pickerStyle(.segmented)
                } footer: {
                    Text("Accurate knows common objects and is right more often. Wide knows many more kinds of objects but guesses wrong more often. Neither changes the drone alarm. Turn everyday objects off for a faster drone scan. 2× zoom helps with small or far drones.")
                }

                Section {
                    Toggle("Alarm sound", isOn: $model.soundOn)
                } header: {
                    Text("Alarm")
                } footer: {
                    Text("The siren plays even in Silent mode. The phone vibrates every second while the alert is raised.")
                }

                Section("Models") {
                    ForEach(model.models, id: \.name) { info in
                        LabeledContent(info.name, value: "\(info.side) px · \(info.classes) classes")
                    }
                    LabeledContent("App version", value: Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "-")
                }
            }
            .navigationTitle("Settings")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                }
            }
        }
    }

    private func objectLabel(_ object: ObjectModel) -> String {
        guard let kinds = model.objectKinds[object] else { return object.title }
        return "\(object.title) · \(kinds) kinds"
    }
}
