import CoreGraphics

/// The square letterbox the models were trained and scored with (Ultralytics): scale the frame to fit,
/// centre it, pad the rest with grey 114. Maps model boxes back to the frame.
struct Letterbox: Equatable, Sendable {
    /// Model input side in pixels (1280 for the drone model, 640 for everyday objects).
    let side: Int
    /// Source frame size in pixels.
    let frame: CGSize
    /// The frame's size once scaled into the input.
    let content: CGSize
    /// Left padding in input pixels.
    let padLeft: CGFloat
    /// Top padding in input pixels.
    let padTop: CGFloat

    init(frame: CGSize, side: Int) {
        let target = CGFloat(side)
        let scale = min(target / frame.width, target / frame.height)
        let content = CGSize(width: (frame.width * scale).rounded(), height: (frame.height * scale).rounded())
        self.side = side
        self.frame = frame
        self.content = content
        self.padLeft = ((target - content.width) / 2).rounded(.down)
        self.padTop = ((target - content.height) / 2).rounded(.down)
    }

    /// Padding below the content. Core Image draws from the bottom up, so it places the content with this.
    var padBottom: CGFloat { CGFloat(side) - content.height - padTop }

    /// A model box (corners in input pixels) as a rect normalised to the frame, clipped to it.
    /// Returns nil if nothing of the box is inside the frame.
    func frameRect(x1: CGFloat, y1: CGFloat, x2: CGFloat, y2: CGFloat) -> CGRect? {
        func clamp(_ v: CGFloat) -> CGFloat { min(max(v, 0), 1) }
        let left = clamp((x1 - padLeft) / content.width)
        let right = clamp((x2 - padLeft) / content.width)
        let top = clamp((y1 - padTop) / content.height)
        let bottom = clamp((y2 - padTop) / content.height)
        guard right > left, bottom > top else { return nil }
        return CGRect(x: left, y: top, width: right - left, height: bottom - top)
    }
}

/// How a preview layer with aspect-fill shows a frame in a view: scaled to cover it, centred, edges cut off.
struct AspectFill: Equatable, Sendable {
    let frame: CGSize
    let view: CGSize

    /// A rect normalised to the frame, in view points.
    func viewRect(_ normalized: CGRect) -> CGRect {
        guard frame.width > 0, frame.height > 0 else { return .zero }
        let scale = max(view.width / frame.width, view.height / frame.height)
        let shown = CGSize(width: frame.width * scale, height: frame.height * scale)
        let origin = CGPoint(x: (view.width - shown.width) / 2, y: (view.height - shown.height) / 2)
        return CGRect(
            x: origin.x + normalized.minX * shown.width,
            y: origin.y + normalized.minY * shown.height,
            width: normalized.width * shown.width,
            height: normalized.height * shown.height
        )
    }
}
