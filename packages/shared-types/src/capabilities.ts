export interface CapabilityEntry {
  key: string;
  label: string;
  android: "supported" | "permission_required" | "limited" | "unsupported";
  ios: "supported" | "permission_required" | "limited" | "unsupported";
  androidMechanism: string;
  iosMechanism: string;
  notes: string;
}

export const PLATFORM_CAPABILITY_MATRIX: CapabilityEntry[] = [
  {
    key: "screen_capture",
    label: "Live Screen Sharing",
    android: "permission_required",
    ios: "permission_required",
    androidMechanism: "MediaProjection API + foregroundServiceType=\"mediaProjection\"",
    iosMechanism: "ReplayKit Broadcast Upload Extension + App Group IPC",
    notes: "Both require explicit user consent per session and show a persistent OS indicator.",
  },
  {
    key: "live_voice",
    label: "Full-Duplex Live Voice",
    android: "permission_required",
    ios: "permission_required",
    androidMechanism: "AudioRecord/AudioTrack with AcousticEchoCanceler & NoiseSuppressor",
    iosMechanism: "AVAudioEngine voiceProcessingIO (hardware AEC/NS)",
    notes: "Supports natural barge-in and interruption on both platforms.",
  },
  {
    key: "screen_understanding",
    label: "Real-Time Screen Understanding",
    android: "supported",
    ios: "supported",
    androidMechanism: "Sampled JPEG frames + perceptual hash diff + vision provider",
    iosMechanism: "Sampled JPEG frames from Broadcast Extension + vision provider",
    notes: "Uses adaptive sampling to reduce bandwidth and inference cost.",
  },
  {
    key: "ui_tree_inspection",
    label: "Cross-App UI Hierarchy Inspection",
    android: "permission_required",
    ios: "unsupported",
    androidMechanism: "AccessibilityService (AccessibilityNodeInfo tree, password-redacted)",
    iosMechanism: "Not exposed to third-party apps by iOS sandbox",
    notes: "On iOS, Vela relies strictly on user-broadcasted screen frames.",
  },
  {
    key: "arbitrary_tap_type",
    label: "Tap, Long Press, Scroll & Type in Other Apps",
    android: "permission_required",
    ios: "unsupported",
    androidMechanism: "AccessibilityService performAction & dispatchGesture",
    iosMechanism: "Unavailable under iOS security model",
    notes: "Sensitive actions always require explicit user confirmation on Android.",
  },
  {
    key: "app_intents_shortcuts",
    label: "App Intents & Shortcuts",
    android: "supported",
    ios: "supported",
    androidMechanism: "Android Intents & App Actions",
    iosMechanism: "AppIntents framework & AppShortcutsProvider",
    notes: "Primary structured automation mechanism on iOS.",
  },
  {
    key: "deep_links",
    label: "Deep Links & Universal Links",
    android: "supported",
    ios: "supported",
    androidMechanism: "Intent.ACTION_VIEW / App Links",
    iosMechanism: "UIApplication.open / Universal Links",
    notes: "Opens supported URLs and app screens with confirmation for sensitive targets.",
  },
  {
    key: "background_execution",
    label: "Background Session Continuity",
    android: "permission_required",
    ios: "limited",
    androidMechanism: "Foreground Service notification (mediaProjection + microphone)",
    iosMechanism: "audio UIBackgroundMode + ReplayKit Broadcast Extension process",
    notes: "OS thermal/battery limits may pause inactive sessions; recovery is automatic.",
  },
];
