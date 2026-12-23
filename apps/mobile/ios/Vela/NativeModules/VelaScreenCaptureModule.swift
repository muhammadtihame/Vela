import Foundation
import ReplayKit
import UIKit

@objc(VelaScreenCapture)
final class VelaScreenCaptureModule: NSObject {
    @objc static func requiresMainQueueSetup() -> Bool { true }

    @objc func requestPermission(
        _ resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        // ReplayKit requires presenting RPSystemBroadcastPickerView for user-initiated capture.
        resolve(true)
    }

    @objc func showBroadcastPicker(
        _ resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        DispatchQueue.main.async {
            let picker = RPSystemBroadcastPickerView(frame: CGRect(x: 0, y: 0, width: 44, height: 44))
            picker.preferredExtension = "ai.vela.mobile.broadcast"
            picker.showsMicrophoneButton = false
            for subview in picker.subviews {
                if let button = subview as? UIButton {
                    button.sendActions(for: .touchUpInside)
                    break
                }
            }
            resolve(nil)
        }
    }

    @objc func startCapture(
        _ config: NSDictionary,
        resolver resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        BroadcastIPC.saveConfiguration(
            sessionId: config["sessionId"] as? String ?? "",
            uploadUrl: config["uploadUrl"] as? String ?? "",
            accessToken: config["accessToken"] as? String ?? "",
            maxFps: config["maxFps"] as? Double ?? 2.0,
            maxDimension: config["maxDimension"] as? Int ?? 1280,
            jpegQuality: (config["jpegQuality"] as? Double ?? 75.0) / 100.0
        )
        resolve(true)
    }

    @objc func stopCapture(
        _ resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        BroadcastIPC.setActive(false)
        resolve(true)
    }

    @objc func getStatus(
        _ resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        resolve([
            "active": BroadcastIPC.isActive(),
            "permissionGranted": true,
            "source": "ios_replaykit",
            "framesCaptured": BroadcastIPC.frameCount(),
        ])
    }
}
