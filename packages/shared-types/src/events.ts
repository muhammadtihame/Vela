import type { MobileAction } from "./actions";

export type AgentEvent =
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

export type ExecutionStrategy = "native_realtime" | "modular_inference";

export type ConversationState =
  | "idle"
  | "connecting"
  | "listening"
  | "thinking"
  | "speaking"
  | "interrupted"
  | "reconnecting"
  | "error";

export interface TranscriptEntry {
  id: string;
  role: "user" | "assistant" | "system";
  text: string;
  timestamp: string;
  interrupted?: boolean;
  actionId?: string;
}

export interface AgentEventEnvelope {
  seq: number;
  sessionId: string;
  timestamp: string;
  event: AgentEvent;
}
