import Foundation

/// Shared App Group IPC used between the ReplayKit Broadcast Upload Extension
/// and the main Vela application container.
public enum BroadcastIPC {
    public static let appGroupId = "group.ai.vela.mobile"
    public static let latestFrameFilename = "latest_frame.jpg"
    public static let darwinFrameNotification = "ai.vela.mobile.broadcast.frame" as CFString
    public static let darwinStoppedNotification = "ai.vela.mobile.broadcast.stopped" as CFString

    private static var defaults: UserDefaults? {
        UserDefaults(suiteName: appGroupId)
    }

    public static var containerURL: URL? {
        FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: appGroupId)
    }

    public static func saveConfiguration(
        sessionId: String,
        uploadUrl: String,
        accessToken: String,
        maxFps: Double,
        maxDimension: Int,
        jpegQuality: Double
    ) {
        defaults?.set(sessionId, forKey: "sessionId")
        defaults?.set(uploadUrl, forKey: "uploadUrl")
        defaults?.set(accessToken, forKey: "accessToken")
        defaults?.set(maxFps, forKey: "maxFps")
        defaults?.set(maxDimension, forKey: "maxDimension")
        defaults?.set(jpegQuality, forKey: "jpegQuality")
        defaults?.set(true, forKey: "configured")
    }

    public static func loadConfiguration() -> (sessionId: String, uploadUrl: String, accessToken: String, maxFps: Double, maxDimension: Int, jpegQuality: Double)? {
        guard let d = defaults, d.bool(forKey: "configured") else { return nil }
        return (
            sessionId: d.string(forKey: "sessionId") ?? "",
            uploadUrl: d.string(forKey: "uploadUrl") ?? "",
            accessToken: d.string(forKey: "accessToken") ?? "",
            maxFps: max(0.25, d.double(forKey: "maxFps")),
            maxDimension: max(320, d.integer(forKey: "maxDimension")),
            jpegQuality: min(0.95, max(0.3, d.double(forKey: "jpegQuality")))
        )
    }

    public static func setActive(_ active: Bool) {
        defaults?.set(active, forKey: "broadcastActive")
    }

    public static func isActive() -> Bool {
        defaults?.bool(forKey: "broadcastActive") ?? false
    }

    public static func incrementFrameCount() -> Int {
        let next = (defaults?.integer(forKey: "framesCaptured") ?? 0) + 1
        defaults?.set(next, forKey: "framesCaptured")
        return next
    }

    public static func frameCount() -> Int {
        defaults?.integer(forKey: "framesCaptured") ?? 0
    }

    public static func resetFrameCount() {
        defaults?.set(0, forKey: "framesCaptured")
    }

    public static func postDarwinNotification(_ name: CFString) {
        CFNotificationCenterPostNotification(
            CFNotificationCenterGetDarwinNotifyCenter(),
            CFNotificationName(name),
            nil,
            nil,
            true
        )
    }
}
