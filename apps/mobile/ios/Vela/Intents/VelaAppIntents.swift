import AppIntents
import Foundation

/// App Intents expose supported Vela actions to Siri, Shortcuts, and Spotlight
/// using Apple's sanctioned automation framework (iOS 16+).
@available(iOS 16.0, *)
struct StartVelaSessionIntent: AppIntent {
    static var title: LocalizedStringResource = "Start Vela Live Session"
    static var description = IntentDescription("Opens Vela and starts a live voice conversation.")
    static var openAppWhenRun: Bool = true

    func perform() async throws -> some IntentResult {
        return .result()
    }
}

@available(iOS 16.0, *)
struct AskVelaIntent: AppIntent {
    static var title: LocalizedStringResource = "Ask Vela"
    static var description = IntentDescription("Send a question or task request to Vela.")

    @Parameter(title: "Prompt")
    var prompt: String

    static var openAppWhenRun: Bool = true

    func perform() async throws -> some IntentResult & ProvidesDialog {
        return .result(dialog: "Opening Vela with: \(prompt)")
    }
}

@available(iOS 16.0, *)
struct VelaShortcutsProvider: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(
            intent: StartVelaSessionIntent(),
            phrases: ["Start \(.applicationName)", "Talk to \(.applicationName)"],
            shortTitle: "Talk to Vela",
            systemImageName: "waveform"
        )
        AppShortcut(
            intent: AskVelaIntent(),
            phrases: ["Ask \(.applicationName)"],
            shortTitle: "Ask Vela",
            systemImageName: "sparkles"
        )
    }
}
