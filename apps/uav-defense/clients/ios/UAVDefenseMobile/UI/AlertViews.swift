import SwiftUI

/// A red frame around the whole screen: thick and pulsing while the alert is raised, thin once acknowledged.
struct AlertBorder: View {
    let state: AlertState
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        switch state {
        case .alert:
            TimelineView(.animation(minimumInterval: 1 / 30, paused: reduceMotion)) { context in
                let phase = context.date.timeIntervalSinceReferenceDate * .pi * 1.5
                let strength = reduceMotion ? 1 : 0.5 + 0.5 * abs(sin(phase))
                ZStack {
                    Color.red.opacity(0.18 * strength)
                    Rectangle().strokeBorder(Color.red.opacity(0.4 + 0.6 * strength), lineWidth: 16)
                }
            }
            .allowsHitTesting(false)
        case .acknowledged, .outOfView:
            Rectangle()
                .strokeBorder(Color.red.opacity(0.7), lineWidth: 6)
                .allowsHitTesting(false)
        case .clear, .suspected:
            EmptyView()
        }
    }
}

/// The banner under the status strip while a drone alert is raised, acknowledged, or the drone has gone.
struct AlertBanner: View {
    let state: AlertState
    let drone: Detection?
    let lastDroneAt: Date?
    let acknowledge: () -> Void
    let dismiss: () -> Void

    var body: some View {
        switch state {
        case .alert(let since):
            VStack(alignment: .leading, spacing: 12) {
                HStack(spacing: 8) {
                    Image(systemName: "exclamationmark.triangle.fill")
                    Text("DRONE DETECTED")
                }
                .font(.title2.weight(.heavy))
                Text(details(since: since))
                    .font(.subheadline.weight(.medium))
                    .monospacedDigit()
                Button(action: acknowledge) {
                    Label("Acknowledge", systemImage: "hand.raised.fill")
                        .font(.headline)
                        .frame(maxWidth: .infinity, minHeight: 44)
                }
                .buttonStyle(.borderedProminent)
                .tint(.white)
                .foregroundStyle(.red)
            }
            .padding(16)
            .frame(maxWidth: .infinity, alignment: .leading)
            .foregroundStyle(.white)
            .background(Color.red, in: RoundedRectangle(cornerRadius: 12))
            .accessibilityElement(children: .contain)
            .accessibilityAddTraits(.isHeader)
        case .acknowledged(let since, let at):
            HStack(alignment: .top, spacing: 12) {
                Image(systemName: "bell.slash.fill")
                    .font(.title3)
                VStack(alignment: .leading, spacing: 4) {
                    Text("Drone alert acknowledged")
                        .font(.headline)
                    Text("Raised \(time(since)), acknowledged \(time(at)). \(lastSeen)Clears 3 s after the last sighting.")
                        .font(.footnote)
                        .monospacedDigit()
                }
            }
            .padding(12)
            .frame(maxWidth: .infinity, alignment: .leading)
            .foregroundStyle(.white)
            .background(Color.red.opacity(0.6), in: RoundedRectangle(cornerRadius: 12))
        case .outOfView(let since, let lastSeen):
            VStack(alignment: .leading, spacing: 12) {
                HStack(alignment: .top, spacing: 12) {
                    Image(systemName: "eye.slash.fill")
                        .font(.title3)
                    VStack(alignment: .leading, spacing: 4) {
                        Text("Drone out of view")
                            .font(.headline)
                        Text("Alert at \(time(since)), last seen \(time(lastSeen)). The siren stopped; it sounds again if the drone comes back.")
                            .font(.footnote)
                            .monospacedDigit()
                    }
                }
                Button(action: dismiss) {
                    Text("Dismiss")
                        .font(.headline)
                        .frame(maxWidth: .infinity, minHeight: 44)
                }
                .buttonStyle(.bordered)
                .tint(.white)
            }
            .padding(12)
            .frame(maxWidth: .infinity, alignment: .leading)
            .foregroundStyle(.white)
            .background(Color.red.opacity(0.6), in: RoundedRectangle(cornerRadius: 12))
        case .clear, .suspected:
            EmptyView()
        }
    }

    private func details(since: Date) -> String {
        var parts = ["Since \(time(since))"]
        if let drone {
            parts.append("confidence \(Int((drone.confidence * 100).rounded()))%")
        } else {
            parts.append("not in view now")
        }
        return parts.joined(separator: " · ")
    }

    private var lastSeen: String {
        guard let lastDroneAt else { return "" }
        return "Last seen \(time(lastDroneAt)). "
    }

    private func time(_ date: Date) -> String {
        date.formatted(.dateTime.hour().minute().second())
    }
}
