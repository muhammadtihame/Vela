import Foundation
import UIKit

@objc(VelaIntents)
final class VelaIntentsModule: NSObject {
    @objc static func requiresMainQueueSetup() -> Bool { true }

    @objc func openUrl(
        _ urlString: String,
        resolver resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        DispatchQueue.main.async {
            guard let url = URL(string: urlString), UIApplication.shared.canOpenURL(url) else {
                resolve(false)
                return
            }
            UIApplication.shared.open(url, options: [:]) { success in
                resolve(success)
            }
        }
    }

    @objc func launchIntent(
        _ action: String,
        data: String?,
        resolver resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        // Maps supported actions to URL schemes / Universal Links.
        guard let target = data, let url = URL(string: target) else {
            resolve(false)
            return
        }
        DispatchQueue.main.async {
            UIApplication.shared.open(url, options: [:]) { success in
                resolve(success)
            }
        }
    }
}
