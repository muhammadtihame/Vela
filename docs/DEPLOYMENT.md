# Deployment & Troubleshooting

## Local Stack with Docker Compose

```bash
cp .env.example .env
# Edit .env with strong secrets and at least one AI provider key
docker compose up --build
```

Services started:
- Backend API: `http://localhost:8000` (Swagger UI at `/docs`)
- PostgreSQL 16: `localhost:5432`
- Redis 7: `localhost:6379`
- LiveKit Server: `ws://localhost:7880`
- Prometheus: `http://localhost:9090`

## Database Migrations

```bash
cd backend
alembic upgrade head
```

## Troubleshooting

- **503 No provider configured**: Set `GEMINI_API_KEY`, `OPENAI_API_KEY`, or `LOCAL_AI_ENABLED=true` in `.env` and restart.
- **Mobile Android emulator cannot reach localhost**: Use `http://10.0.2.2:8000/api/v1` (default in Profile settings).
- **Android 14+ foreground service crash**: Ensure `FOREGROUND_SERVICE_MEDIA_PROJECTION` is declared in manifest and user consent from `createScreenCaptureIntent()` completes before starting `ScreenCaptureService`.
- **iOS ReplayKit extension killed immediately**: Stay within the 50 MB RAM limit; `SampleHandler.swift` wraps processing in `autoreleasepool` and downscales to 1280px max.
- **WebSocket closes with code 4401**: Realtime token expired (default 300s). Call `POST /api/v1/sessions/{id}/token` to refresh.
