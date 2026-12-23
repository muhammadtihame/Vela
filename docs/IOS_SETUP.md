# iOS Setup & Real-Device Testing Guide

> **Note on OS Limits**: iOS does not allow ordinary third-party apps to inspect, tap, scroll, or type inside other applications. Vela on iOS provides full-duplex live voice, ReplayKit screen understanding, App Intents, Shortcuts, and Universal Links.

## Prerequisites

- macOS with Xcode 15.4+ or 16+
- CocoaPods (`gem install cocoapods`)
- Apple Developer Account with signing certificate & provisioning profiles
- Physical iPhone running iOS 16.0+ (Simulators cannot validate ReplayKit Broadcast Upload Extensions or background audio interruption behavior)

## Xcode Target Setup

1. Open `apps/mobile/ios/` after running `pod install`:
   ```bash
   cd apps/mobile/ios
   pod install
   ```
2. Ensure two targets exist with identical App Group entitlement `group.ai.vela.mobile`:
   - Main App: `Vela` (`ai.vela.mobile`)
   - Broadcast Upload Extension: `VelaBroadcastExtension` (`ai.vela.mobile.broadcast`)
3. Add `VelaBroadcastExtension/SampleHandler.swift` and `Vela/Shared/BroadcastIPC.swift` to the extension target.
4. Register the Objective-C/Swift bridges (`VelaScreenCaptureModule`, `VelaAudioModule`, `VelaIntentsModule`) in the main target.
5. Configure Automatic Signing or upload distribution certificates for TestFlight.

## Real-Device Testing Checklist

1. Start a live session and verify the orange microphone indicator appears.
2. Open Screen Share Setup and invoke the `RPSystemBroadcastPickerView`.
3. Select **Vela Screen Share** and tap **Start Broadcast**; verify the red iOS status bar indicator appears.
4. Switch to Safari or Mail; confirm sampled JPEG frames upload while memory stays below the 50 MB extension limit.
5. Test **App Intents**: Say *"Siri, talk to Vela"* and verify the app launches.
6. Verify stopping the broadcast from Control Center immediately ends frame streaming.

## App Store Privacy Disclosures

- Microphone audio: processed for real-time voice interaction, not used for tracking
- Screen broadcast frames: transient inference only, not permanently stored
- Clear explanation in `NSMicrophoneUsageDescription`
