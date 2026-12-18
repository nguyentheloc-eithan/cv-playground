import CoreGraphics
import CoreVideo
import ImageIO
import UIKit

/// Turns a still image into the same kind of buffer the camera delivers (32-bit BGRA, upright).
/// Used by the debug still-image source and the model tests.
enum PixelBufferImage {
    static func load(path: String) -> (UIImage, CVPixelBuffer)? {
        guard let image = UIImage(contentsOfFile: path), let upright = upright(image), let buffer = make(upright) else {
            return nil
        }
        return (UIImage(cgImage: upright), buffer)
    }

    /// Draws the image with its EXIF orientation applied.
    static func upright(_ image: UIImage) -> CGImage? {
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        return UIGraphicsImageRenderer(size: image.size, format: format).image { _ in
            image.draw(in: CGRect(origin: .zero, size: image.size))
        }.cgImage
    }

    static func make(_ image: CGImage) -> CVPixelBuffer? {
        var created: CVPixelBuffer?
        let attributes: [CFString: Any] = [kCVPixelBufferIOSurfacePropertiesKey: [String: Any]()]
        CVPixelBufferCreate(nil, image.width, image.height, kCVPixelFormatType_32BGRA, attributes as CFDictionary, &created)
        guard let buffer = created else { return nil }
        CVPixelBufferLockBaseAddress(buffer, [])
        defer { CVPixelBufferUnlockBaseAddress(buffer, []) }
        guard let context = CGContext(
            data: CVPixelBufferGetBaseAddress(buffer),
            width: image.width,
            height: image.height,
            bitsPerComponent: 8,
            bytesPerRow: CVPixelBufferGetBytesPerRow(buffer),
            space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue
        ) else { return nil }
        context.draw(image, in: CGRect(x: 0, y: 0, width: image.width, height: image.height))
        return buffer
    }
}
