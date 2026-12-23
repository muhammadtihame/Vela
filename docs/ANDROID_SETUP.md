# Android Setup & Real-Device Testing Guide

## Prerequisites

- Android Studio (Koala or newer) / Android SDK Platform 35
- Build Tools 35.0.0
- JDK 17+
- Physical Android device (Android 10+ recommended; Android 14+ required to verify `foregroundServiceType="mediaProjection|microphone"`)

## Build & Run

```bash
cd apps/mobile
npm install
npx react-native run-android
```

For a release build:

```bash
export VELA_RELEASE_STORE_FILE=/path/to/vela-release.keystore
export VELA_RELEASE_STORE_PASSWORD=your_store_password
export VELA_RELEASE_KEY_ALIAS=vela
export VELA_RELEASE_KEY_PASSWORD=your_key_password

cd apps/mobile/android
./gradlew assembleRelease
```

## Real-Device Testing Checklist

1. **Screen Capture Permission**: Open Screen Share Setup, accept the OS MediaProjection dialog, and confirm the persistent notification *"Vela is viewing your screen"* appears with a **Stop** action.
2. **Background Continuation**: Switch to Chrome or another app; verify frames continue streaming at <= 2 FPS and static screens are skipped.
3. **Sensitive Field Protection**: Focus a password input (`inputType="textPassword"`); verify `VelaAccessibilityService.isSensitiveInputFocused()` returns `true` and uploads pause automatically.
4. **Accessibility Service**: Enable *Vela Assistant Actions* in **Settings > Accessibility**. Test semantic tap, scroll, and text entry; verify password nodes report `[REDACTED_PASSWORD]`.
5. **Immediate Termination**: Tap **Stop** in the notification or in-app banner; verify `ScreenCaptureService` stops immediately and the notification is removed.

## Google Play Policy Checklist

- Prominent in-app disclosure before requesting Accessibility permission
- Justify `FOREGROUND_SERVICE_MEDIA_PROJECTION` and `FOREGROUND_SERVICE_MICROPHONE` in Play Console
- Never run hidden/covert capture without active user notification
- Confirm user approval before sending messages, submitting forms, or making payments
