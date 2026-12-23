<div align="center">

<img src="docs/assets/hero-banner.png" alt="Vela — Cross-Platform Multimodal AI Mobile Agent" width="100%" />

<br /><br />

<img src="docs/assets/vela-logo.png" alt="Vela Logo" width="84" />

# Vela

**A Cross-Platform, Real-Time Multimodal AI Mobile Agent for Android & iOS**

Talk naturally while sharing your smartphone screen. Vela sees what is on screen in real time, responds with interruptible voice, plans structured tasks, and executes permitted native actions behind explicit user confirmation.

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-3B82F6.svg?style=flat-square" alt="License: Apache 2.0" /></a>
  <a href=".github/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/muhammadtihame/Vela/ci.yml?branch=main&style=flat-square&label=CI" alt="CI Status" /></a>
  <img src="https://img.shields.io/badge/Mobile-React_Native_0.76_%7C_TypeScript-09090B?style=flat-square" alt="React Native 0.76" />
  <img src="https://img.shields.io/badge/Backend-FastAPI_%7C_Python_3.12-09090B?style=flat-square" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Platforms-Android_10%2B_%7C_iOS_16%2B-22C55E?style=flat-square" alt="Android and iOS" />
</p>

[Features](#-key-features) •
[UI Showcase](#-mobile-app-showcase) •
[Architecture](#%EF%B8%8F-system-architecture) •
[Capabilities](#-platform-capability-matrix) •
[Quick Start](#-quick-start) •
[API](#-api-overview) •
[Security](#-security--privacy) •
[Docs](#-documentation)

</div>

---

## ✨ Overview

**Vela** is an independent, production-oriented mobile AI agent—not a turn-based chatbot. It pairs a **React Native + TypeScript** client and **native OS modules** (**Kotlin** for Android, **Swift** for iOS) with a **FastAPI + PostgreSQL + Redis + LiveKit** backend and a **provider-independent AI layer** supporting **Google Gemini**, **OpenAI**, and **local OpenAI-compatible inference** (Ollama / vLLM / llama.cpp).

Users can:
1. Start a continuous, full-duplex voice session with natural barge-in interruption.
2. Broadcast their smartphone screen with explicit OS consent and a persistent stop control.
3. Navigate other apps while Vela observes sampled, deduplicated frames in real time.
4. Ask questions about anything displayed on screen and receive concise spoken responses.
5. Request multi-step tasks and approve or reject every sensitive action before execution.

---

## 📱 Mobile App Showcase

<div align="center">
  <img src="docs/assets/app-showcase.png" alt="Vela Mobile App Screens — Home, Live Conversation, and Confirmation Modal" width="100%" />
</div>

| Screen | Purpose |
|---|---|
| **Welcome & Auth** | Account registration and login backed by JWT authentication |
| **Home** | Live microphone/screen-share status pills, quick entry to live session and settings |
| **Live Conversation** | 7-bar animated audio waveform, active screen-share banner with instant **Stop**, live transcript with interruption markers, **Mute / Interrupt / End Session**, connection quality |
| **Screen Share Setup** | Explicit consent flow for Android `MediaProjection` or iOS ReplayKit `RPSystemBroadcastPickerView` |
| **Session History** | Past sessions, execution strategy, processed/received frame counts, estimated cost |
| **Memory Controls** | Add, view, export, and delete Fernet-encrypted user preferences and facts |
| **AI Providers** | Switch between Google Gemini, OpenAI, and Local providers with live availability & hourly cost estimates |
| **Privacy & Capabilities** | Transparent runtime Android vs. iOS capability matrix and Accessibility settings shortcut |
| **Profile & Account** | Saved form-fill profile fields, dark/light theme switcher, configurable backend URL |

---

## 🚀 Key Features

- **Full-Duplex Interruptible Voice** — Native streaming PCM16 audio with hardware acoustic echo cancellation (AEC), noise suppression (NS), voice activity events, and instant barge-in playback flush (`agent.interrupted`).
- **Adaptive Screen Understanding** — On-device and server-side frame processing with resizing (`1280px` max), JPEG compression (`quality=75`), 64-bit perceptual difference hashing (`dHash`), duplicate frame discarding, and dynamic sampling intervals (`2.0 FPS` max during motion, throttled when static).
- **Observe → Plan → Policy Gate → Act → Verify Loop** — Structured JSON task plans with mandatory server-side confirmation checks, duplicate-action prevention, step limits, and post-action outcome verification.
- **Provider-Independent AI Layer** — Swap seamlessly between **Strategy A (`native_realtime`)** and **Strategy B (`modular_inference`)** across Google Gemini, OpenAI, and local Ollama/vLLM servers—with zero API keys embedded in the mobile binary.
- **Security by Design** — Prompt-injection screening and delimiter fencing for untrusted screen content, password/payment field skipping and redaction, mandatory confirmation for sensitive actions, Fernet-encrypted memory storage, short-lived LiveKit/WebSocket tokens, and immutable audit logging.
- **Cost & Telemetry Awareness** — Per-session usage tracking, Prometheus metrics endpoint, and an hourly cost estimator grounded in measured frame deduplication rates.

---

## 🏗️ System Architecture

<div align="center">
  <img src="docs/assets/architecture.png" alt="Vela Technical Architecture Diagram" width="100%" />
</div>

> *Note on current implementation details:* The default backend configuration targets `gemini-2.0-flash-live-001` / `gemini-2.0-flash` / `gemini-2.5-pro` (Google Gemini), `gpt-4o-realtime-preview` / `gpt-4o` (OpenAI), and `llava:13b` / `qwen2.5:14b` (local OpenAI-compatible). Persistent memory is stored in PostgreSQL (or SQLite in local dev/test) with **Fernet** encryption at rest—not an external vector database.

### Two Execution Strategies

| Strategy | How It Works | Best For |
|---|---|---|
| **`native_realtime`** *(Strategy A)* | Connects directly to native multimodal streaming APIs (Gemini Live Bidi WebSocket or OpenAI Realtime WebSocket) for audio + video frames | Lowest latency, natural full-duplex speech & barge-in |
| **`modular_inference`** *(Strategy B)* | Calls dedicated `VisionProvider` and `ReasoningProvider` adapters independently | Cost optimization, hybrid routing, local/self-hosted inference |

### Realtime Event Protocol

Vela communicates over authenticated WebSocket streams (`/api/v1/sessions/{id}/events`) and LiveKit/WebRTC rooms using typed envelopes defined in [`packages/shared-types/src/events.ts`](packages/shared-types/src/events.ts):

```ts
type AgentEvent =
  | { type: "session.started"; sessionId?: string; strategy?: ExecutionStrategy; timestamp?: string }
  | { type: "session.reconnected"; sessionId: string; lastSequence?: number }
  | { type: "session.ended"; reason?: string }
  | { type: "user.speech.started" }
  | { type: "user.speech.ended"; transcript?: string }
  | { type: "agent.thinking"; phase?: string }
  | { type: "agent.text.delta"; text: string }
  | { type: "agent.audio.started" }
  | { type: "agent.audio.chunk"; data: string; sampleRate?: number; mimeType?: string }
  | { type: "agent.audio.ended" }
  | { type: "agent.interrupted" }
  | { type: "screen.frame.accepted"; sequence: number; changeScore: number; nextIntervalMs: number }
  | { type: "screen.frame.skipped"; reason: "duplicate" | "rate_limited" | "sensitive_content" }
  | { type: "tool.started"; name: string; actionId?: string }
  | { type: "tool.confirmation_required"; actionId: string; action: MobileAction; reason: string }
  | { type: "tool.completed"; name: string; actionId?: string; verified?: boolean; result?: string }
  | { type: "error"; message: string; code?: string; recoverable?: boolean };
```

---

## 📊 Platform Capability Matrix

Vela respects each operating system's security model and never claims unsupported automation capabilities on iOS.

| Capability | Android | iOS |
|---|---|---|
| **Live Screen Sharing** | `MediaProjection` + Foreground Service (`mediaProjection`) | `ReplayKit` Broadcast Upload Extension + App Group IPC |
| **Full-Duplex Live Voice** | `AudioRecord` / `AudioTrack` with hardware AEC & NS | `AVAudioEngine` voice processing (hardware AEC & NS) |
| **Real-Time Screen Understanding** | Supported (sampled JPEG + dedup) | Supported (sampled JPEG from extension) |
| **Cross-App UI Hierarchy Inspection** | `AccessibilityService` (password fields redacted) | **Unsupported** (restricted by iOS sandbox) |
| **Tap, Long Press, Scroll & Type in Other Apps** | `AccessibilityService` + confirmation policy gate | **Unsupported** (restricted by iOS sandbox) |
| **App Intents & Shortcuts** | Android Intents | `AppIntents` & `AppShortcutsProvider` (iOS 16+) |
| **Deep Links / Universal Links** | Supported (`Intent.ACTION_VIEW`) | Supported (`UIApplication.open`) |
| **Background Continuity** | Persistent foreground service notification | `audio` background mode + Broadcast Extension |

---

## 🤖 Supported AI Providers & Cost Model

Sending 2 raw FPS for an entire hour (7,200 frames) is unnecessarily expensive. Vela's `AdaptiveFrameProcessor` skips static screens and downscales/compresses frames before inference.

| Provider ID | Modalities | Env Variable(s) | Default Models | Est. Cost / Active Hr* |
|---|---|---|---|---|
| `google` | Realtime A/V, Vision, Reasoning, Tools | `GEMINI_API_KEY` | `gemini-2.0-flash-live-001`, `gemini-2.0-flash`, `gemini-2.5-pro` | **~$0.46 / hr** |
| `openai` | Realtime A/V, Vision, Reasoning, Tools | `OPENAI_API_KEY` | `gpt-4o-realtime-preview`, `gpt-4o` | **~$9.63 / hr** |
| `local` | Vision, Reasoning (OpenAI-compatible) | `LOCAL_AI_ENABLED=true`, `LOCAL_AI_BASE_URL` | `llava:13b`, `qwen2.5:14b` | **$0.00 API** |

*\*Measured via `scripts/benchmark_frames.py` across 20 simulated 1440×3120 captures (75.0% deduplicated, 396.3 KB PNG → 39.2 KB JPEG, **90.1% bandwidth saved**).*

> No AI responses are mocked in production code. If a provider's API key is not configured, the registry raises an explicit `ProviderUnavailableError` (HTTP `503` on `/agent/execute`).

---

## 🗂️ Repository Layout

```text
vela/
├── apps/mobile/                      # React Native 0.76 + TypeScript + Native Android & iOS
│   ├── src/
│   │   ├── screens/                  # 9 complete screens (Welcome, Home, Live, Settings, etc.)
│   │   ├── components/               # AudioWaveform, ScreenShareBanner, ActionConfirmModal, etc.
│   │   ├── services/                 # apiClient, realtimeClient (backoff + recovery), actionBridge
│   │   ├── native/                   # Typed JS/TS bridges & runtime capability matrix
│   │   ├── store/                    # Zustand stores (auth, session, settings, memory)
│   │   ├── theme/                    # Minimalist dark & light design tokens
│   │   └── __tests__/                # Jest unit tests
│   ├── android/                      # Kotlin: MediaProjection, ForegroundService, AccessibilityService, Audio, Compose
│   └── ios/                          # Swift: ReplayKit Broadcast Upload Extension, App Group IPC, App Intents, SwiftUI
├── backend/
│   ├── app/
│   │   ├── api/v1/                   # Auth, sessions, frames, WS events, memory, providers, agent, health
│   │   ├── agent/                    # Orchestrator, planner, policy tool_router, verifier
│   │   ├── providers/                # Abstract base, registry, OpenAI, Google Gemini, Local adapters
│   │   ├── services/                 # frame_processor, prompt_guard, livekit_service, memory, audit, session
│   │   ├── core/                     # config, JSON logging, security (bcrypt/JWT/Fernet), rate_limit, telemetry
│   │   └── db/                       # Async SQLAlchemy models, session factory, Redis state store
│   ├── alembic/                      # Database migrations (0001_initial_schema.py)
│   └── pyproject.toml                # Pinned Python 3.12+ manifest & pytest/ruff/mypy config
├── packages/shared-types/            # Shared TypeScript contracts (@vela/shared-types)
├── infrastructure/                   # Dockerfile.backend, livekit.yaml, prometheus.yml
├── scripts/                          # setup.sh, test_all.sh, benchmark_frames.py
├── tests/                            # Pytest suite (mocked providers for CI)
├── docs/                             # Detailed guides + README assets/
├── .github/workflows/ci.yml          # GitHub Actions CI (ruff, mypy, pytest, tsc, jest)
├── docker-compose.yml                # Postgres 16, Redis 7, LiveKit, Backend, Prometheus
├── .env.example                      # Environment variable template (zero hardcoded secrets)
└── LICENSE                           # Apache License 2.0
```

---

## ⚡ Quick Start

### Prerequisites

- **Python 3.12+** (recommended: `uv` or `venv`)
- **Node.js 20+** and `npm`
- **Docker & Docker Compose** (optional, for the full backend stack)
- **Android Studio / SDK 35** + physical Android 10+/14+ device (for Android native screen sharing & Accessibility)
- **macOS / Xcode 15.4+** + CocoaPods + physical iPhone on iOS 16+ (for iOS ReplayKit extension & App Intents)

### 1. Configure Environment

```bash
git clone https://github.com/muhammadtihame/Vela.git
cd Vela
cp .env.example .env
```

Edit `.env` to set a strong `VELA_JWT_SECRET`, `VELA_ENCRYPTION_KEY`, and at least one AI provider key (`GEMINI_API_KEY`, `OPENAI_API_KEY`, or `LOCAL_AI_ENABLED=true`).

### 2. Run the Full Backend Stack (Docker Compose)

```bash
docker compose up --build
```

| Service | URL / Port | Purpose |
|---|---|---|
| **Vela Backend API** | `http://localhost:8000` (Swagger at `/docs`) | FastAPI gateway, agent orchestrator, WS events |
| **PostgreSQL 16** | `localhost:5432` | Users, sessions, encrypted memory, audit logs |
| **Redis 7** | `localhost:6379` | Ephemeral session & reconnection state |
| **LiveKit Server** | `ws://localhost:7880` | WebRTC audio/video transport |
| **Prometheus** | `http://localhost:9090` | Scrapes `/api/v1/metrics` |

### 3. Run Locally Without Docker

```bash
# Backend
python3 -m venv .venv && source .venv/bin/activate
pip install -e "./backend[dev]"
cd backend && uvicorn app.main:app --reload

# Shared Types & Mobile Workspace (in a new terminal)
npm install
npm run build:types
npm run test:mobile
```

### 4. Run on Physical Devices

- **Android**: Follow [docs/ANDROID_SETUP.md](docs/ANDROID_SETUP.md) (`npx react-native run-android` — default API host for emulator is `http://10.0.2.2:8000/api/v1`, configurable in Profile settings).
- **iOS**: Follow [docs/IOS_SETUP.md](docs/IOS_SETUP.md) (`pod install`, configure shared App Group `group.ai.vela.mobile` on both `Vela` and `VelaBroadcastExtension` targets).

---

## 🔌 API Overview

All routes are prefixed with `/api/v1`. Protected routes require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` · `/ready` · `/metrics` | Liveness, readiness + cost estimates, Prometheus metrics |
| `POST` | `/auth/register` · `/auth/login` | Register/authenticate user and issue JWT |
| `GET` / `PATCH` | `/auth/me` | Fetch or update profile & saved form-fill information |
| `GET` / `POST` | `/sessions` | List recent sessions or start a new live session |
| `GET` / `DELETE` | `/sessions/{id}` | Inspect session stats or immediately terminate sharing |
| `POST` | `/sessions/{id}/token` | Issue short-lived LiveKit & WebSocket session tokens |
| `POST` | `/sessions/{id}/frames` | Multipart screen-frame ingestion with adaptive dedup & optional analysis |
| `WS` | `/sessions/{id}/events?token=` | Realtime `AgentEvent` stream, barge-in interruption, reconnection |
| `GET` / `POST` / `DELETE` | `/memory` · `/memory/{id}` · `/memory/export` | Encrypted user-controlled memory CRUD & JSON export |
| `GET` / `POST` | `/providers` · `/providers/select` | Discover providers, cost/latency metadata, and set preferences |
| `POST` | `/agent/execute` | Run Observe → Plan → Policy Gate for a user instruction |
| `POST` | `/agent/confirm` | Approve/reject action and verify post-action state |

See the complete specification in [docs/API.md](docs/API.md).

---

## 🔐 Security & Privacy

- **Untrusted Screen Content Defense** — OCR text, UI trees, and screen summaries are screened by [`prompt_guard.py`](backend/app/services/prompt_guard.py), delimiter escape attempts (`</untrusted_screen_content>`) are neutralized, and all screen content is fenced inside `<untrusted_screen_content>` tags. Prompt-injection detections are recorded in `audit_events`.
- **Server-Side Mandatory Confirmation Gate** — Regardless of model output, [`tool_router.py`](backend/app/agent/tool_router.py) enforces explicit user confirmation for sending messages, submitting applications, payments/purchases, deleting data, sharing personal info, and changing security settings.
- **Sensitive Field Protection** — Android's `VelaAccessibilityService` pauses frame uploads while password inputs are focused and replaces password text with `[REDACTED_PASSWORD]`. The backend rejects SSNs, card numbers, and raw API keys from memory records.
- **Transient Screen Processing** — Screen frames are **never permanently stored** by default (`STORE_SCREEN_FRAMES=false`).
- **Auth & Encryption** — `bcrypt` password hashing (cost 12), short-lived JWT realtime tokens (default 300s), Fernet-encrypted memory at rest, and Android cleartext disabled outside local dev hosts.

---

## 🧪 Testing & Verification

Run the full suite locally with [`scripts/test_all.sh`](scripts/test_all.sh) or individual commands:

```bash
# Backend lint, typecheck, and pytest suite (uses isolated SQLite & mock providers)
ruff check --config backend/pyproject.toml backend/app tests
mypy --config-file backend/pyproject.toml backend/app
PYTHONPATH=backend pytest -c backend/pyproject.toml tests -v

# Frame deduplication & hourly cost benchmark
python3 scripts/benchmark_frames.py

# Shared types & React Native mobile checks
npm run build:types
npm run typecheck:mobile
npm run test:mobile

# Validate Docker Compose configuration
docker compose config --quiet
```

Latest verified checks in Linux CI environment:
- `pytest`: **16 passed** (auth, sessions, LiveKit/WS tokens, adaptive frame dedup, prompt-injection guard, encrypted memory, provider fallback, Android confirmation/verification, iOS gating, barge-in & reconnection)
- `ruff`: **All checks passed**
- `mypy`: **0 issues across 46 source files**
- `@vela/shared-types` & `@vela/mobile` `tsc`: **0 errors**
- Mobile `jest`: **2 suites, 5 tests passed**
- `docker compose config`: **valid**

---

## ⚠️ Known Limitations & Device Requirements

- **Native builds & physical devices**: Live MediaProjection capture, Android Accessibility automation, iOS ReplayKit Broadcast Upload Extensions, and App Intents cannot be validated in emulators/simulators or headless Linux CI alone—use physical devices per the setup guides.
- **iOS sandbox**: Third-party iOS apps cannot inspect or automate other apps' UI hierarchies. Vela provides full-duplex voice, ReplayKit screen understanding, App Intents, Shortcuts, and Universal Links on iOS.
- **API keys required for live AI**: Configure `GEMINI_API_KEY`, `OPENAI_API_KEY`, or a local OpenAI-compatible inference server in `.env`.

---

## 📚 Documentation

- [Architecture & Design Decisions](docs/ARCHITECTURE.md)
- [Android Setup & Real-Device Testing](docs/ANDROID_SETUP.md)
- [iOS Setup, ReplayKit & App Intents](docs/IOS_SETUP.md)
- [AI Providers & Cost Model](docs/AI_PROVIDERS.md)
- [Security & Privacy Model](docs/SECURITY.md)
- [API Reference](docs/API.md)
- [Deployment & Troubleshooting](docs/DEPLOYMENT.md)

---

## 🤝 Contributing

Contributions are welcome! Please fork the repository, create a feature branch, ensure all CI checks (`ruff`, `mypy`, `pytest`, `tsc`, `jest`) pass, and open a pull request. Never commit API keys, `.env` files, keystores, or provisioning profiles.

---

## 📄 License

Licensed under the [Apache License, Version 2.0](LICENSE). Copyright 2026 **muhammadtihame**.
