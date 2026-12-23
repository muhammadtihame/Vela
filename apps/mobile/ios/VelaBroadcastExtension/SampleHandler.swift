import CoreImage
import Foundation
import ReplayKit
import UIKit

/// ReplayKit Broadcast Upload Extension handler.
/// Samples screen frames conservatively to stay well under iOS's 50 MB extension memory cap,
/// skips near-duplicate frames, and uploads compressed JPEGs to the Vela backend.
final class SampleHandler: RPBroadcastSampleHandler {
    private let ciContext = CIContext(options: [.useSoftwareRenderer: false])
    private var lastFrameTimestamp: TimeInterval = 0
    private var previousLumaSample: [UInt8]?
    private let urlSession: URLSession = {
        let cfg = URLSessionConfiguration.ephemeral
        cfg.timeoutIntervalForRequest = 10
        return URLSession(configuration: cfg)
    }()

    override func broadcastStarted(withSetupInfo setupInfo: [String: NSObject]?) {
        BroadcastIPC.resetFrameCount()
        BroadcastIPC.setActive(true)
        lastFrameTimestamp = 0
        previousLumaSample = nil
    }

    override func broadcastFinished() {
        BroadcastIPC.setActive(false)
        previousLumaSample = nil
        BroadcastIPC.postDarwinNotification(BroadcastIPC.darwinStoppedNotification)
    }

    override func processSampleBuffer(_ sampleBuffer: CMSampleBuffer, with sampleBufferType: RPSampleBufferType) {
        guard sampleBufferType == .video else { return }
        guard let config = BroadcastIPC.loadConfiguration() else { return }

        let now = Date().timeIntervalSince1970
        let minInterval = 1.0 / max(0.25, config.maxFps)
        if now - lastFrameTimestamp < minInterval {
            return
        }
        lastFrameTimestamp = now

        autoreleasepool {
            guard let imageBuffer = CMSampleBufferGetImageBuffer(sampleBuffer) else { return }
            let ciImage = CIImage(cvPixelBuffer: imageBuffer)
            let extent = ciImage.extent
            let maxSide = max(extent.width, extent.height)
            let scale = maxSide > CGFloat(config.maxDimension)
                ? CGFloat(config.maxDimension) / maxSide
                : 1.0
            let scaled = scale < 1.0
                ? ciImage.transformed(by: CGAffineTransform(scaleX: scale, y: scale))
                : ciImage

            guard let cgImage = ciContext.createCGImage(scaled, from: scaled.extent) else { return }
            let uiImage = UIImage(cgImage: cgImage)
            let sample = computeLumaSample(cgImage: cgImage, size: 16)
            if let prev = previousLumaSample, meanDiff(prev, sample) < 0.04 {
                return
            }
            previousLumaSample = sample

            guard let jpegData = uiImage.jpegData(compressionQuality: config.jpegQuality) else { return }
            if let container = BroadcastIPC.containerURL {
                let target = container.appendingPathComponent(BroadcastIPC.latestFrameFilename)
                try? jpegData.write(to: target, options: .atomic)
                BroadcastIPC.postDarwinNotification(BroadcastIPC.darwinFrameNotification)
            }

            let seq = BroadcastIPC.incrementFrameCount()
            if !config.uploadUrl.isEmpty, let url = URL(string: config.uploadUrl) {
                uploadFrame(url: url, token: config.accessToken, sequence: seq, jpegData: jpegData)
            }
        }
    }

    private func computeLumaSample(cgImage: CGImage, size: Int) -> [UInt8] {
        var bytes = [UInt8](repeating: 0, count: size * size)
        guard let ctx = CGContext(
            data: &bytes,
            width: size,
            height: size,
            bitsPerComponent: 8,
            bytesPerRow: size,
            space: CGColorSpaceCreateDeviceGray(),
            bitmapInfo: CGImageAlphaInfo.none.rawValue
        ) else {
            return bytes
        }
        ctx.draw(cgImage, in: CGRect(x: 0, y: 0, width: size, height: size))
        return bytes
    }

    private func meanDiff(_ a: [UInt8], _ b: [UInt8]) -> Double {
        guard a.count == b.count, !a.isEmpty else { return 1.0 }
        let total = zip(a, b).reduce(0) { $0 + abs(Int($1.0) - Int($1.1)) }
        return Double(total) / Double(a.count * 255)
    }

    private func uploadFrame(url: URL, token: String, sequence: Int, jpegData: Data) {
        let boundary = "VelaBoundary-\(UUID().uuidString)"
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("multipart/form-data; boundary=\(boundary)", forHTTPHeaderField: "Content-Type")
        if !token.isEmpty {
            request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        }

        var body = Data()
        body.append("--\(boundary)\r\n".data(using: .utf8)!)
        body.append("Content-Disposition: form-data; name=\"sequence\"\r\n\r\n\(sequence)\r\n".data(using: .utf8)!)
        body.append("--\(boundary)\r\n".data(using: .utf8)!)
        body.append("Content-Disposition: form-data; name=\"frame\"; filename=\"frame_\(sequence).jpg\"\r\n".data(using: .utf8)!)
        body.append("Content-Type: image/jpeg\r\n\r\n".data(using: .utf8)!)
        body.append(jpegData)
        body.append("\r\n--\(boundary)--\r\n".data(using: .utf8)!)
        request.httpBody = body

        urlSession.dataTask(with: request).resume()
    }
}
