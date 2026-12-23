# AI Providers & Cost Model

Vela uses a provider-independent architecture in `backend/app/providers/`. No API keys are ever shipped inside the mobile binary.

## Supported Providers

| Provider ID | Modalities | Env Key(s) | Default Models |
|---|---|---|---|
| `google` | Realtime Audio/Video, Vision, Reasoning, Tools | `GEMINI_API_KEY` | `gemini-2.0-flash-live-001`, `gemini-2.0-flash`, `gemini-2.5-pro` |
| `openai` | Realtime Audio/Video, Vision, Reasoning, Tools | `OPENAI_API_KEY` | `gpt-4o-realtime-preview`, `gpt-4o` |
| `local` | Vision, Reasoning (OpenAI-compatible) | `LOCAL_AI_ENABLED=true`, `LOCAL_AI_BASE_URL` | `llava:13b`, `qwen2.5:14b` |

## Estimated Cost Per Hour (2 FPS Raw + Adaptive Deduplication)

Sending 2 raw FPS for an entire hour (7,200 frames) is expensive without deduplication. Vela's `AdaptiveFrameProcessor` skips static frames using `dHash` + normalized pixel diff. Assuming ~65–75% duplicate skip ratio, 30% user speech, and 35% assistant speech:

- **Google Gemini Live** (`gemini-2.0-flash-live-001`): ~$0.40–$0.50 / active hour
- **OpenAI Realtime** (`gpt-4o-realtime-preview`): ~$8.00–$10.00 / active hour (driven by audio output tokens)
- **Local Inference** (Ollama / vLLM): $0.00 API cost (hardware/electricity only)

Run `python3 scripts/benchmark_frames.py` to measure exact compression, skip ratio, CPU time, and hourly estimates on synthetic captures.
