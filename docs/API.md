# API Reference (`/api/v1`)

All endpoints except `/health`, `/ready`, `/metrics`, `/auth/register`, and `/auth/login` require `Authorization: Bearer <access_token>`.

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Liveness check |
| `GET` | `/ready` | Readiness check, provider status, hourly cost estimates |
| `GET` | `/metrics` | Prometheus text metrics |
| `POST` | `/auth/register` | Register account and issue JWT |
| `POST` | `/auth/login` | Authenticate and issue JWT |
| `GET` | `/auth/me` | Fetch current user profile |
| `PATCH` | `/auth/me` | Update profile name and saved form-fill info |
| `GET` | `/sessions` | List recent user sessions |
| `POST` | `/sessions` | Start a new live session |
| `GET` | `/sessions/{id}` | Retrieve session state and cost stats |
| `DELETE` | `/sessions/{id}` | End session & immediately stop sharing |
| `POST` | `/sessions/{id}/token` | Issue short-lived LiveKit & WebSocket tokens |
| `POST` | `/sessions/{id}/frames` | Multipart screen-frame ingestion with adaptive dedup & optional analysis |
| `WS` | `/sessions/{id}/events?token=` | Realtime event protocol (`AgentEvent`, barge-in, reconnect) |
| `GET` | `/memory` | List active decrypted memory records |
| `GET` | `/memory/export` | Export all user memory records as JSON |
| `POST` | `/memory` | Add encrypted memory record (secrets rejected) |
| `DELETE` | `/memory/{id}` | Delete a memory record |
| `GET` | `/providers` | List providers, availability, latency, hourly cost |
| `POST` | `/providers/select` | Update preferred strategy & providers |
| `POST` | `/agent/execute` | Run Observe-Plan-Policy Gate for a user instruction |
| `POST` | `/agent/confirm` | Approve/reject action and verify post-action state |
