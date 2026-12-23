# Vela — Cross-Platform Multimodal AI Mobile Agent

Vela is a production-oriented, independent multimodal AI mobile assistant engineered for **Android** (Kotlin, MediaProjection, Foreground Service, Accessibility Service, Jetpack Compose) and **iOS** (Swift, ReplayKit Broadcast Upload Extension, App Intents, Shortcuts, SwiftUI), powered by a **React Native + TypeScript** client and a **FastAPI + PostgreSQL + Redis + LiveKit** backend with a provider-independent AI layer (**Google Gemini**, **OpenAI**, and **local Ollama/vLLM**).

## Repository Layout

```text
vela/
├── apps/mobile/             # React Native + TypeScript + native Android (Kotlin) & iOS (Swift)
├── backend/                 # FastAPI, SQLAlchemy async, Alembic, AI providers, Agent Orchestrator
├── packages/shared-types/   # Shared TypeScript contracts (AgentEvent, MobileAction, DTOs, Capabilities)
├── infrastructure/          # Dockerfile, LiveKit config, Prometheus config
├── scripts/                 # setup.sh, test_all.sh, benchmark_frames.py
├── tests/                   # Pytest integration & unit suite (with mock providers)
├── docs/                    # Architecture, Android, iOS, Providers, Security, API, Deployment
├── .github/workflows/ci.yml # CI pipeline for lint, typecheck, and tests
├── docker-compose.yml       # Local stack (Postgres, Redis, LiveKit, Backend, Prometheus)
└── .env.example             # Environment variable template (no hardcoded secrets)
```

## Quick Start

### 1. Backend (Local Python)
```bash
cp .env.example .env
python3 -m venv .venv && source .venv/bin/activate
pip install -e "./backend[dev]"
cd backend && uvicorn app.main:app --reload
```

### 2. Full Stack (Docker Compose)
```bash
docker compose up --build
```

### 3. Shared Types & Mobile App
```bash
npm install
npm run build:types
npm run test:mobile
```

### 4. Frame Processing & Cost Benchmark
```bash
python3 scripts/benchmark_frames.py
```

## Documentation

- [Architecture & Capability Matrix](docs/ARCHITECTURE.md)
- [Android Setup & Real-Device Testing](docs/ANDROID_SETUP.md)
- [iOS Setup & ReplayKit Guide](docs/IOS_SETUP.md)
- [AI Providers & Cost Model](docs/AI_PROVIDERS.md)
- [Security & Privacy](docs/SECURITY.md)
- [API Reference](docs/API.md)
- [Deployment & Troubleshooting](docs/DEPLOYMENT.md)

## Honest Platform Limits

- **Android** supports user-approved MediaProjection screen sharing, `AccessibilityService` UI inspection (passwords redacted), tap/long-press/scroll/type, global navigation, and Intents.
- **iOS** supports user-approved ReplayKit screen broadcasting, full-duplex voice, App Intents, Shortcuts, and Universal Links. iOS does **not** allow third-party apps to tap, scroll, or type inside other applications, and Vela enforces and communicates this limit explicitly.

## License

Licensed under the [Apache License, Version 2.0](LICENSE).

