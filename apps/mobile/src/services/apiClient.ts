import type {
  AgentConfirmRequest,
  AgentExecuteRequest,
  AgentExecuteResponse,
  AuthTokens,
  ExecutionStrategy,
  MemoryRecord,
  ProviderListResponse,
  RealtimeTokenResponse,
  SessionRecord,
  UserProfile,
} from "@vela/shared-types";
import { useAuthStore } from "../store/useAuthStore";
import { useSettingsStore } from "../store/useSettingsStore";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const baseUrl = useSettingsStore.getState().apiBaseUrl.replace(/\/+$/, "");
  const token = useAuthStore.getState().token;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${baseUrl}${path}`, { ...init, headers });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body.detail) {
        detail = body.detail;
      }
    } catch {
      // ignore non-JSON body
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

function mapUser(raw: Record<string, unknown>): UserProfile {
  return {
    id: String(raw.id),
    email: String(raw.email),
    fullName: String(raw.full_name ?? raw.fullName ?? ""),
    createdAt: String(raw.created_at ?? raw.createdAt ?? ""),
    savedProfile: (raw.saved_profile ?? raw.savedProfile ?? {}) as Record<string, string>,
  };
}

function mapSession(raw: Record<string, unknown>): SessionRecord {
  return {
    id: String(raw.id),
    userId: String(raw.user_id ?? raw.userId),
    status: raw.status as SessionRecord["status"],
    strategy: raw.strategy as ExecutionStrategy,
    realtimeProvider: String(raw.realtime_provider ?? raw.realtimeProvider),
    visionProvider: String(raw.vision_provider ?? raw.visionProvider),
    reasoningProvider: String(raw.reasoning_provider ?? raw.reasoningProvider),
    screenSharingActive: Boolean(raw.screen_sharing_active ?? raw.screenSharingActive),
    microphoneActive: Boolean(raw.microphone_active ?? raw.microphoneActive),
    createdAt: String(raw.created_at ?? raw.createdAt),
    expiresAt: String(raw.expires_at ?? raw.expiresAt),
    estimatedCostUsd: Number(raw.estimated_cost_usd ?? raw.estimatedCostUsd ?? 0),
    framesReceived: Number(raw.frames_received ?? raw.framesReceived ?? 0),
    framesProcessed: Number(raw.frames_processed ?? raw.framesProcessed ?? 0),
    audioSeconds: Number(raw.audio_seconds ?? raw.audioSeconds ?? 0),
  };
}

export const apiClient = {
  async register(email: string, password: string, fullName: string): Promise<AuthTokens> {
    const raw = await request<Record<string, unknown>>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, full_name: fullName }),
    });
    return {
      accessToken: String(raw.access_token),
      tokenType: "bearer",
      expiresIn: Number(raw.expires_in),
      user: mapUser(raw.user as Record<string, unknown>),
    };
  },

  async login(email: string, password: string): Promise<AuthTokens> {
    const raw = await request<Record<string, unknown>>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    return {
      accessToken: String(raw.access_token),
      tokenType: "bearer",
      expiresIn: Number(raw.expires_in),
      user: mapUser(raw.user as Record<string, unknown>),
    };
  },

  async updateProfile(fullName: string, savedProfile: Record<string, string>): Promise<UserProfile> {
    const raw = await request<Record<string, unknown>>("/auth/me", {
      method: "PATCH",
      body: JSON.stringify({ full_name: fullName, saved_profile: savedProfile }),
    });
    return mapUser(raw);
  },

  async listSessions(): Promise<SessionRecord[]> {
    const raw = await request<Record<string, unknown>[]>("/sessions");
    return raw.map(mapSession);
  },

  async createSession(input: {
    strategy?: ExecutionStrategy;
    visionProvider?: string;
    reasoningProvider?: string;
    screenSharingConsent: boolean;
    microphoneConsent: boolean;
  }): Promise<SessionRecord> {
    const raw = await request<Record<string, unknown>>("/sessions", {
      method: "POST",
      body: JSON.stringify({
        strategy: input.strategy,
        vision_provider: input.visionProvider,
        reasoning_provider: input.reasoningProvider,
        screen_sharing_consent: input.screenSharingConsent,
        microphone_consent: input.microphoneConsent,
      }),
    });
    return mapSession(raw);
  },

  async endSession(sessionId: string): Promise<SessionRecord> {
    const raw = await request<Record<string, unknown>>(`/sessions/${sessionId}`, {
      method: "DELETE",
    });
    return mapSession(raw);
  },

  async issueRealtimeToken(sessionId: string): Promise<RealtimeTokenResponse> {
    const raw = await request<Record<string, unknown>>(`/sessions/${sessionId}/token`, {
      method: "POST",
    });
    return {
      sessionId: String(raw.session_id),
      livekitUrl: String(raw.livekit_url),
      livekitToken: String(raw.livekit_token),
      livekitConfigured: Boolean(raw.livekit_configured),
      roomName: String(raw.room_name),
      wsUrl: String(raw.ws_url),
      wsToken: String(raw.ws_token),
      expiresInSeconds: Number(raw.expires_in_seconds),
    };
  },

  async listMemories(): Promise<MemoryRecord[]> {
    const raw = await request<Record<string, unknown>[]>("/memory");
    return raw.map((r) => ({
      id: String(r.id),
      userId: String(r.user_id),
      category: r.category as MemoryRecord["category"],
      content: String(r.content),
      createdAt: String(r.created_at),
      expiresAt: r.expires_at ? String(r.expires_at) : null,
      userApproved: Boolean(r.user_approved),
    }));
  },

  async createMemory(category: MemoryRecord["category"], content: string): Promise<MemoryRecord> {
    const r = await request<Record<string, unknown>>("/memory", {
      method: "POST",
      body: JSON.stringify({ category, content, user_approved: true }),
    });
    return {
      id: String(r.id),
      userId: String(r.user_id),
      category: r.category as MemoryRecord["category"],
      content: String(r.content),
      createdAt: String(r.created_at),
      expiresAt: r.expires_at ? String(r.expires_at) : null,
      userApproved: Boolean(r.user_approved),
    };
  },

  async deleteMemory(id: string): Promise<void> {
    await request<void>(`/memory/${id}`, { method: "DELETE" });
  },

  async listProviders(): Promise<ProviderListResponse> {
    const raw = await request<Record<string, unknown>>("/providers");
    const providers = (raw.providers as Record<string, unknown>[]).map((p) => ({
      id: String(p.id),
      name: String(p.name),
      modalities: p.modalities as ProviderListResponse["providers"][number]["modalities"],
      available: Boolean(p.available),
      availabilityReason: p.availability_reason ? String(p.availability_reason) : undefined,
      estimatedCostPerHourUsd: Number(p.estimated_cost_per_hour_usd),
      latencyTier: p.latency_tier as "low" | "medium" | "high",
      supportsStreaming: Boolean(p.supports_streaming),
      supportsToolCalling: Boolean(p.supports_tool_calling),
      models: p.models as Record<string, string>,
    }));
    return {
      providers,
      activeStrategy: raw.active_strategy as ExecutionStrategy,
      selectedRealtime: String(raw.selected_realtime),
      selectedVision: String(raw.selected_vision),
      selectedReasoning: String(raw.selected_reasoning),
    };
  },

  async selectProviders(input: {
    strategy?: ExecutionStrategy;
    realtimeProvider?: string;
    visionProvider?: string;
    reasoningProvider?: string;
  }): Promise<ProviderListResponse> {
    await request<Record<string, unknown>>("/providers/select", {
      method: "POST",
      body: JSON.stringify({
        strategy: input.strategy,
        realtime_provider: input.realtimeProvider,
        vision_provider: input.visionProvider,
        reasoning_provider: input.reasoningProvider,
      }),
    });
    return apiClient.listProviders();
  },

  async executeAgent(req: AgentExecuteRequest): Promise<AgentExecuteResponse> {
    return request<AgentExecuteResponse>("/agent/execute", {
      method: "POST",
      body: JSON.stringify({
        session_id: req.sessionId,
        instruction: req.instruction,
        platform: req.platform,
        screen_context: req.screenContext,
        ui_tree: req.uiTree ?? [],
      }),
    });
  },

  async confirmAction(req: AgentConfirmRequest): Promise<Record<string, unknown>> {
    return request<Record<string, unknown>>("/agent/confirm", {
      method: "POST",
      body: JSON.stringify({
        session_id: req.sessionId,
        action_id: req.actionId,
        approved: req.approved,
        platform: req.platform,
        client_result: req.clientResult
          ? {
              action_id: req.clientResult.actionId,
              success: req.clientResult.success,
              verified: req.clientResult.verified,
              message: req.clientResult.message,
              platform: req.clientResult.platform,
              unsupported_on_platform: req.clientResult.unsupportedOnPlatform ?? false,
              error_code: req.clientResult.errorCode,
              post_state_summary: req.clientResult.postStateSummary,
            }
          : null,
      }),
    });
  },
};
