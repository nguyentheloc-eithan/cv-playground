import SwiftUI

extension DetectionKind {
    var color: Color {
        switch self {
        case .drone: .red
        case .aerial: .orange
        case .object: .cyan
        }
    }
}

/// A box and a label for every detection, placed over the aspect-filled camera picture.
struct DetectionOverlay: View {
    let detections: [Detection]
    let frameSize: CGSize

    var body: some View {
        GeometryReader { geometry in
            let mapping = AspectFill(frame: frameSize, view: geometry.size)
            let screen = CGRect(origin: .zero, size: geometry.size)
            ForEach(detections) { detection in
                let rect = mapping.viewRect(detection.rect)
                DetectionBox(detection: detection)
                    .frame(width: max(rect.width, 2), height: max(rect.height, 2))
                    .position(x: rect.midX, y: rect.midY)
                // The camera picture is cut off at the sides, so keep each label on the visible part of its box:
                // above the box, or just inside it when the box reaches the top.
                let visible = rect.intersection(screen)
                if !visible.isNull {
                    DetectionLabel(detection: detection)
                        .frame(height: Self.labelHeight)
                        .offset(
                            x: min(visible.minX, screen.width - Self.labelRoom),
                            y: visible.minY >= Self.labelHeight ? visible.minY - Self.labelHeight : visible.minY
                        )
                        .frame(width: screen.width, height: screen.height, alignment: .topLeading)
                }
            }
        }
        .allowsHitTesting(false)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(summary)
    }

    private static let labelHeight: CGFloat = 20
    /// Labels start at least this far from the right edge, so most fit on screen.
    private static let labelRoom: CGFloat = 120

    private var summary: String {
        let drones = detections.filter { $0.kind == .drone }.count
        return drones > 0 ? "\(drones) drone on screen, \(detections.count) objects in total" : "\(detections.count) objects on screen"
    }
}

private struct DetectionBox: View {
    let detection: Detection

    var body: some View {
        let isDrone = detection.kind == .drone
        Rectangle()
            .strokeBorder(detection.kind.color, lineWidth: isDrone ? 3 : 2)
            .background(detection.kind.color.opacity(isDrone ? 0.15 : 0))
    }
}

private struct DetectionLabel: View {
    let detection: Detection

    var body: some View {
        let isDrone = detection.kind == .drone
        HStack(spacing: 4) {
            if isDrone {
                Image(systemName: "exclamationmark.triangle.fill")
            }
            Text(isDrone ? "DRONE" : detection.label)
            Text("\(Int((detection.confidence * 100).rounded()))%")
                .monospacedDigit()
        }
        .font(.caption.weight(isDrone ? .bold : .semibold))
        .lineLimit(1)
        .fixedSize()
        .padding(.horizontal, 4)
        .padding(.vertical, 2)
        .foregroundStyle(detection.kind == .object ? .black : .white)
        .background(detection.kind.color)
    }
}
