export type MobileActionType = "tap" | "long_press" | "scroll" | "type" | "navigate" | "open_url";

export interface MobileAction {
  id: string;
  type: MobileActionType;
  target?: string;
  payload?: Record<string, unknown>;
  requiresConfirmation: boolean;
  confirmationReason?: string;
  platformSupport?: {
    android: boolean;
    ios: boolean;
    iosNote?: string;
  };
}

export type AgentActionType =
  | "inspect_screen"
  | "identify_form_fields"
  | "fill_personal_information"
  | "verify_fields"
  | "tap"
  | "long_press"
  | "scroll"
  | "type_text"
  | "navigate"
  | "open_url"
  | "ask_confirmation"
  | "finish";

export interface AgentAction {
  action: AgentActionType;
  target?: string | null;
  value?: string | null;
  requiresConfirmation: boolean;
  reason?: string | null;
  coordinates?: { x: number; y: number } | null;
  scrollDirection?: "up" | "down" | "left" | "right" | null;
}

export interface AgentPlanStep {
  index: number;
  action: AgentActionType;
  target?: string | null;
  value?: string | null;
  requiresConfirmation: boolean;
  status: "pending" | "awaiting_confirmation" | "running" | "verified" | "failed" | "skipped";
  verificationNote?: string | null;
}

export interface AgentPlan {
  planId: string;
  goal: string;
  steps: AgentPlanStep[];
  createdAt: string;
  untrustedContentDetected: boolean;
}

export interface AccessibilityNodeSnapshot {
  id: string;
  className: string;
  text?: string;
  contentDescription?: string;
  resourceId?: string;
  bounds: { left: number; top: number; right: number; bottom: number };
  clickable: boolean;
  editable: boolean;
  scrollable: boolean;
  sensitive: boolean;
  children?: AccessibilityNodeSnapshot[];
}

export interface ActionExecutionResult {
  actionId: string;
  success: boolean;
  verified: boolean;
  message: string;
  platform: "android" | "ios";
  unsupportedOnPlatform?: boolean;
  errorCode?: string;
  postStateSummary?: string;
}
