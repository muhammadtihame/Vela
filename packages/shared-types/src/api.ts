import type { ExecutionStrategy } from "./events";
import type { AgentPlan, ActionExecutionResult, MobileAction } from "./actions";

export interface AuthTokens {
  accessToken: string;
  tokenType: "bearer";
  expiresIn: number;
  user: UserProfile;
}

export interface UserProfile {
  id: string;
  email: string;
  fullName: string;
  createdAt: string;
  savedProfile: Record<string, string>;
}

export interface SessionRecord {
  id: string;
  userId: string;
  status: "active" | "paused" | "ended" | "expired";
  strategy: ExecutionStrategy;
  realtimeProvider: string;
  visionProvider: string;
  reasoningProvider: string;
  screenSharingActive: boolean;
  microphoneActive: boolean;
  createdAt: string;
  expiresAt: string;
  estimatedCostUsd: number;
  framesReceived: number;
  framesProcessed: number;
  audioSeconds: number;
}

export interface RealtimeTokenResponse {
  sessionId: string;
  livekitUrl: string;
  livekitToken: string;
  livekitConfigured: boolean;
  roomName: string;
  wsUrl: string;
  wsToken: string;
  expiresInSeconds: number;
}

export interface MemoryRecord {
  id: string;
  userId: string;
  category: "preference" | "profile" | "summary" | "instruction" | "fact" | "task_context";
  content: string;
  createdAt: string;
  expiresAt: string | null;
  userApproved: boolean;
}

export interface ProviderInfo {
  id: string;
  name: string;
  modalities: Array<"realtime_audio" | "realtime_video" | "vision" | "reasoning" | "tools">;
  available: boolean;
  availabilityReason?: string;
  estimatedCostPerHourUsd: number;
  latencyTier: "low" | "medium" | "high";
  supportsStreaming: boolean;
  supportsToolCalling: boolean;
  models: Record<string, string>;
}

export interface ProviderListResponse {
  providers: ProviderInfo[];
  activeStrategy: ExecutionStrategy;
  selectedRealtime: string;
  selectedVision: string;
  selectedReasoning: string;
}

export interface AgentExecuteRequest {
  sessionId: string;
  instruction: string;
  platform: "android" | "ios";
  screenContext?: string;
  uiTree?: Record<string, unknown>[];
}

export interface AgentExecuteResponse {
  sessionId: string;
  plan: AgentPlan;
  nextAction: MobileAction | null;
  requiresConfirmation: boolean;
  status: "planned" | "awaiting_confirmation" | "executing" | "completed" | "blocked";
  message: string;
}

export interface AgentConfirmRequest {
  sessionId: string;
  actionId: string;
  approved: boolean;
  platform: "android" | "ios";
  clientResult?: ActionExecutionResult;
}
