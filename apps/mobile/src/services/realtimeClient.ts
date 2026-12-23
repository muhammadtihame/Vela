import type { AgentEvent, AgentEventEnvelope } from "@vela/shared-types";

export interface RealtimeClientOptions {
  wsUrl: string;
  wsToken: string;
  sessionId: string;
  maxReconnectAttempts?: number;
  baseReconnectDelayMs?: number;
  onEvent: (event: AgentEvent, seq: number) => void;
  onConnectionChange: (status: "connected" | "reconnecting" | "disconnected") => void;
}

export class RealtimeEventClient {
  private ws: WebSocket | null = null;
  private closedManually = false;
  private reconnectAttempts = 0;
  private lastSequence = 0;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;

  constructor(private readonly opts: RealtimeClientOptions) {}

  connect(): void {
    this.closedManually = false;
    const separator = this.opts.wsUrl.includes("?") ? "&" : "?";
    const fullUrl = `${this.opts.wsUrl}${separator}token=${encodeURIComponent(this.opts.wsToken)}`;
    this.ws = new WebSocket(fullUrl);

    this.ws.onopen = () => {
      const wasReconnect = this.reconnectAttempts > 0;
      this.reconnectAttempts = 0;
      this.opts.onConnectionChange("connected");
      if (wasReconnect) {
        this.send({ type: "session.reconnect", lastSequence: this.lastSequence });
      }
    };

    this.ws.onmessage = (message) => {
      try {
        const parsed = JSON.parse(String(message.data)) as AgentEventEnvelope | { type: "pong"; seq: number };
        if ("seq" in parsed && typeof parsed.seq === "number") {
          this.lastSequence = Math.max(this.lastSequence, parsed.seq);
        }
        if ("event" in parsed && parsed.event) {
          this.opts.onEvent(parsed.event, parsed.seq);
        }
      } catch {
        this.opts.onEvent({ type: "error", message: "Malformed event from server" }, this.lastSequence);
      }
    };

    this.ws.onerror = () => {
      this.opts.onEvent(
        { type: "error", message: "Realtime connection error", recoverable: true },
        this.lastSequence
      );
    };

    this.ws.onclose = () => {
      if (this.closedManually) {
        this.opts.onConnectionChange("disconnected");
        return;
      }
      this.scheduleReconnect();
    };
  }

  private scheduleReconnect(): void {
    const maxAttempts = this.opts.maxReconnectAttempts ?? 5;
    if (this.reconnectAttempts >= maxAttempts) {
      this.opts.onConnectionChange("disconnected");
      return;
    }
    this.reconnectAttempts += 1;
    const base = this.opts.baseReconnectDelayMs ?? 1000;
    const delayMs = Math.min(15000, base * 2 ** (this.reconnectAttempts - 1));
    this.opts.onConnectionChange("reconnecting");
    this.reconnectTimer = setTimeout(() => this.connect(), delayMs);
  }

  send(payload: Record<string, unknown>): boolean {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      return false;
    }
    this.ws.send(JSON.stringify(payload));
    return true;
  }

  interrupt(): void {
    this.send({ type: "agent.interrupt" });
  }

  disconnect(): void {
    this.closedManually = true;
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.ws) {
      this.send({ type: "session.end" });
      this.ws.close();
      this.ws = null;
    }
    this.opts.onConnectionChange("disconnected");
  }
}
