import { create } from "zustand";
import type {
  ConversationState,
  ExecutionStrategy,
  MobileAction,
  SessionRecord,
  TranscriptEntry,
} from "@vela/shared-types";

interface SessionState {
  activeSession: SessionRecord | null;
  history: SessionRecord[];
  conversationState: ConversationState;
  microphoneActive: boolean;
  microphoneMuted: boolean;
  screenSharingActive: boolean;
  connectionQuality: "excellent" | "good" | "poor" | "disconnected";
  lastError: string | null;
  transcript: TranscriptEntry[];
  pendingConfirmation: { action: MobileAction; reason: string } | null;
  strategy: ExecutionStrategy;

  setSession: (session: SessionRecord | null) => void;
  addToHistory: (session: SessionRecord) => void;
  setConversationState: (state: ConversationState) => void;
  setMicrophoneActive: (active: boolean) => void;
  setMicrophoneMuted: (muted: boolean) => void;
  setScreenSharingActive: (active: boolean) => void;
  setConnectionQuality: (quality: SessionState["connectionQuality"]) => void;
  setError: (error: string | null) => void;
  appendTranscript: (entry: TranscriptEntry) => void;
  markLastAssistantInterrupted: () => void;
  setPendingConfirmation: (pending: { action: MobileAction; reason: string } | null) => void;
  resetLiveState: () => void;
}

export const useSessionStore = create<SessionState>((set) => ({
  activeSession: null,
  history: [],
  conversationState: "idle",
  microphoneActive: false,
  microphoneMuted: false,
  screenSharingActive: false,
  connectionQuality: "disconnected",
  lastError: null,
  transcript: [],
  pendingConfirmation: null,
  strategy: "native_realtime",

  setSession: (session) => set({ activeSession: session }),
  addToHistory: (session) =>
    set((s) => ({ history: [session, ...s.history.filter((h) => h.id !== session.id)] })),
  setConversationState: (conversationState) => set({ conversationState }),
  setMicrophoneActive: (microphoneActive) => set({ microphoneActive }),
  setMicrophoneMuted: (microphoneMuted) => set({ microphoneMuted }),
  setScreenSharingActive: (screenSharingActive) => set({ screenSharingActive }),
  setConnectionQuality: (connectionQuality) => set({ connectionQuality }),
  setError: (lastError) => set({ lastError }),
  appendTranscript: (entry) => set((s) => ({ transcript: [...s.transcript, entry] })),
  markLastAssistantInterrupted: () =>
    set((s) => {
      const copy = [...s.transcript];
      for (let i = copy.length - 1; i >= 0; i -= 1) {
        if (copy[i].role === "assistant") {
          copy[i] = { ...copy[i], interrupted: true };
          break;
        }
      }
      return { transcript: copy, conversationState: "interrupted" };
    }),
  setPendingConfirmation: (pendingConfirmation) => set({ pendingConfirmation }),
  resetLiveState: () =>
    set({
      activeSession: null,
      conversationState: "idle",
      microphoneActive: false,
      microphoneMuted: false,
      screenSharingActive: false,
      connectionQuality: "disconnected",
      lastError: null,
      pendingConfirmation: null,
    }),
}));
