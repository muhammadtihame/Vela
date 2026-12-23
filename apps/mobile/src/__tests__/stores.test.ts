import { useSessionStore } from "../store/useSessionStore";
import { useAuthStore } from "../store/useAuthStore";

describe("Zustand stores", () => {
  beforeEach(() => {
    useSessionStore.getState().resetLiveState();
    useAuthStore.getState().logout();
  });

  test("marks last assistant transcript entry interrupted", () => {
    const store = useSessionStore.getState();
    store.appendTranscript({
      id: "1",
      role: "assistant",
      text: "You are looking at an internship form.",
      timestamp: new Date().toISOString(),
    });
    store.markLastAssistantInterrupted();
    const updated = useSessionStore.getState();
    expect(updated.conversationState).toBe("interrupted");
    expect(updated.transcript[0].interrupted).toBe(true);
  });

  test("auth login and logout cycle", () => {
    useAuthStore.getState().setAuth("tok", {
      id: "u1",
      email: "a@b.com",
      fullName: "Alex",
      createdAt: "2026-12-23T00:00:00Z",
      savedProfile: {},
    });
    expect(useAuthStore.getState().token).toBe("tok");
    useAuthStore.getState().logout();
    expect(useAuthStore.getState().token).toBeNull();
  });
});
