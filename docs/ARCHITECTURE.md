# Vela Architecture

Vela is a cross-platform multimodal AI mobile agent organized as a modular monolith with native OS integrations.

## High-Level Flow

```
                 MOBILE APPLICATION (React Native + TS)
                                  |
                  +---------------+---------------+
                  |                               |
             MICROPHONE                     SCREEN SHARE
        (AudioRecord / AVAudio)       (MediaProjection / ReplayKit)
                  |                               |
                  +---------------+---------------+
                                  |
                  REALTIME LAYER (LiveKit / WebRTC / WSS)
                                  |
                  BACKEND GATEWAY (FastAPI + AsyncIO)
                                  |
                  SESSION MANAGER (PostgreSQL + Redis)
                                  |
                  AGENT ORCHESTRATOR (Observe-Plan-Act-Verify)
                                  |
           +----------------------+----------------------+
           |                      |                      |
     VOICE/REALTIME            VISION                REASONING
    (Gemini / OpenAI)     (Gemini/OpenAI/Local)  (OpenAI/Gemini/Local)
           |                      |                      |
           +----------------------+----------------------+
                                  |
                     TOOL ROUTER (Policy + Audit Gate)
                                  |
           +----------------------+----------------------+
           |                      |                      |
     DEEP LINKS            MOBILE ACTIONS          MEMORY SYSTEM
  (AppLinks/UnivLinks)  (Android A11y / iOS Intents) (Fernet + SQL)
```

## Two Execution Strategies

1. **`native_realtime` (Strategy A)**: Opens a direct WebSocket bidirectional session to a native multimodal provider (Google Gemini Live or OpenAI Realtime) for lowest audio/video latency and server-side barge-in.
2. **`modular_inference` (Strategy B)**: Routes audio, vision frames (`VisionProvider`), and structured task planning (`ReasoningProvider`) independently—enabling cost optimization and local inference via Ollama/vLLM.

## Platform Capability Matrix

| Capability | Android | iOS |
|---|---|---|
| Live Screen Sharing | MediaProjection + Foreground Service (`mediaProjection`) | ReplayKit Broadcast Upload Extension + App Group IPC |
| Full-Duplex Voice | `AudioRecord`/`AudioTrack` + AEC/NS | `AVAudioEngine` voice processing (AEC/NS) |
| Real-Time Screen Understanding | Supported | Supported |
| Cross-App UI Tree Inspection | `AccessibilityService` (passwords redacted) | Unsupported (iOS sandbox) |
| Tap / Long Press / Scroll / Type in Other Apps | `AccessibilityService` + confirmation gate | Unsupported (iOS sandbox) |
| App Intents & Shortcuts | Android Intents | `AppIntents` / `AppShortcutsProvider` |
| Deep Links / Universal Links | Supported | Supported |

## Adaptive Screen Frame Processing

Defaults defined in `SCREEN_CONFIG`:
- Max FPS: `2.0` (dynamically reduced to ~0.28 FPS when screen is static)
- Max image dimension: `1280px`
- Format: `JPEG`, quality `75`
- Deduplication: 64-bit perceptual difference hash (`dHash`) + normalized pixel diff
- Password/payment fields: skipped on-device and rejected server-side
- Persistence: screen frames are **not** stored permanently by default
