import React, { useEffect, useRef, useState } from "react";
import { SafeAreaView, StyleSheet, Text, View } from "react-native";
import { useTheme } from "../theme/ThemeContext";
import { useSessionStore } from "../store/useSessionStore";
import { apiClient } from "../services/apiClient";
import { RealtimeEventClient } from "../services/realtimeClient";
import { dispatchMobileAction } from "../services/actionBridge";
import { VelaAudio } from "../native/VelaAudio";
import { VelaScreenCapture } from "../native/VelaScreenCapture";
import { getCurrentPlatform } from "../native/capabilities";
import { AudioWaveform } from "../components/AudioWaveform";
import { ConnectionIndicator } from "../components/ConnectionIndicator";
import { ScreenShareBanner } from "../components/ScreenShareBanner";
import { TranscriptList } from "../components/TranscriptList";
import { ActionConfirmModal } from "../components/ActionConfirmModal";
import { PrimaryButton } from "../components/PrimaryButton";

export function LiveConversationScreen(): React.JSX.Element {
  const { colors } = useTheme();
  const wsClientRef = useRef<RealtimeEventClient | null>(null);
  const [starting, setStarting] = useState(false);

  const {
    activeSession,
    conversationState,
    microphoneMuted,
    screenSharingActive,
    connectionQuality,
    lastError,
    transcript,
    pendingConfirmation,
    setSession,
    addToHistory,
    setConversationState,
    setMicrophoneActive,
    setMicrophoneMuted,
    setScreenSharingActive,
    setConnectionQuality,
    setError,
    appendTranscript,
    markLastAssistantInterrupted,
    setPendingConfirmation,
    resetLiveState,
  } = useSessionStore();

  useEffect(() => {
    return () => {
      wsClientRef.current?.disconnect();
    };
  }, []);

  const startSession = async (): Promise<void> => {
    setStarting(true);
    setError(null);
    setConversationState("connecting");
    try {
      const session = await apiClient.createSession({
        screenSharingConsent: false,
        microphoneConsent: true,
      });
      setSession(session);
      addToHistory(session);

      const tokens = await apiClient.issueRealtimeToken(session.id);
      const client = new RealtimeEventClient({
        wsUrl: tokens.wsUrl,
        wsToken: tokens.wsToken,
        sessionId: session.id,
        onConnectionChange: (status) => {
          setConnectionQuality(
            status === "connected" ? "excellent" : status === "reconnecting" ? "poor" : "disconnected"
          );
          if (status === "reconnecting") {
            setConversationState("reconnecting");
          }
        },
        onEvent: (event) => {
          switch (event.type) {
            case "session.started":
              setConversationState("listening");
              break;
            case "agent.thinking":
              setConversationState("thinking");
              break;
            case "agent.audio.started":
              setConversationState("speaking");
              break;
            case "agent.audio.chunk":
              setConversationState("speaking");
              void VelaAudio.playChunk(event.data, event.sampleRate ?? 24000);
              break;
            case "agent.audio.ended":
              setConversationState("listening");
              break;
            case "agent.interrupted":
              void VelaAudio.interruptPlayback();
              markLastAssistantInterrupted();
              break;
            case "agent.text.delta":
              appendTranscript({
                id: `${Date.now()}-${Math.random()}`,
                role: "assistant",
                text: event.text,
                timestamp: new Date().toISOString(),
              });
              break;
            case "tool.confirmation_required":
              setPendingConfirmation({ action: event.action, reason: event.reason });
              break;
            case "error":
              setError(event.message);
              setConversationState("error");
              break;
            default:
              break;
          }
        },
      });
      wsClientRef.current = client;
      client.connect();

      // Only report mic active if the native module actually starts recording.
      if (VelaAudio.isLinked()) {
        const micOk = await VelaAudio.startStreaming(false);
        setMicrophoneActive(micOk);
      } else {
        setMicrophoneActive(false);
        appendTranscript({
          id: `sys-${Date.now()}`,
          role: "system",
          text: "Connected to realtime event stream. Native microphone streaming requires a device build with VelaAudio linked.",
          timestamp: new Date().toISOString(),
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start session");
      setConversationState("error");
    } finally {
      setStarting(false);
    }
  };

  const endSession = async (): Promise<void> => {
    await VelaScreenCapture.stopCapture();
    await VelaAudio.stopStreaming();
    wsClientRef.current?.disconnect();
    wsClientRef.current = null;
    if (activeSession) {
      try {
        const ended = await apiClient.endSession(activeSession.id);
        addToHistory(ended);
      } catch {
        // ignore network failure during shutdown
      }
    }
    resetLiveState();
  };

  const toggleMute = async (): Promise<void> => {
    const next = !microphoneMuted;
    await VelaAudio.setMuted(next);
    setMicrophoneMuted(next);
  };

  const handleStopScreenShare = async (): Promise<void> => {
    await VelaScreenCapture.stopCapture();
    setScreenSharingActive(false);
  };

  const handleInterrupt = (): void => {
    wsClientRef.current?.interrupt();
    void VelaAudio.interruptPlayback();
    markLastAssistantInterrupted();
  };

  const handleConfirmDecision = async (approved: boolean): Promise<void> => {
    if (!pendingConfirmation || !activeSession) {
      return;
    }
    const { action } = pendingConfirmation;
    setPendingConfirmation(null);

    if (!approved) {
      await apiClient.confirmAction({
        sessionId: activeSession.id,
        actionId: action.id,
        approved: false,
        platform: getCurrentPlatform(),
      });
      return;
    }

    const result = await dispatchMobileAction(action);
    await apiClient.confirmAction({
      sessionId: activeSession.id,
      actionId: action.id,
      approved: true,
      platform: getCurrentPlatform(),
      clientResult: result,
    });
    appendTranscript({
      id: `act-${Date.now()}`,
      role: "system",
      text: result.message,
      timestamp: new Date().toISOString(),
      actionId: action.id,
    });
  };

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: colors.background }]}>
      <View style={styles.container}>
        <View style={styles.topBar}>
          <Text style={[styles.stateLabel, { color: colors.text }]}>
            {conversationState.toUpperCase()}
          </Text>
          <ConnectionIndicator quality={connectionQuality} />
        </View>

        <ScreenShareBanner active={screenSharingActive} onStop={() => void handleStopScreenShare()} />

        {lastError ? (
          <View style={[styles.errorBanner, { backgroundColor: colors.dangerSoft }]}>
            <Text style={[styles.errorText, { color: colors.danger }]}>{lastError}</Text>
          </View>
        ) : null}

        <AudioWaveform state={conversationState} />

        <View style={styles.transcriptWrap}>
          <TranscriptList entries={transcript} />
        </View>

        <View style={styles.controls}>
          {!activeSession ? (
            <PrimaryButton label="Start Session" onPress={() => void startSession()} loading={starting} />
          ) : (
            <>
              <View style={styles.row}>
                <View style={styles.flex}>
                  <PrimaryButton
                    label={microphoneMuted ? "Unmute" : "Mute"}
                    variant="secondary"
                    onPress={() => void toggleMute()}
                  />
                </View>
                <View style={styles.flex}>
                  <PrimaryButton label="Interrupt" variant="secondary" onPress={handleInterrupt} />
                </View>
              </View>
              <PrimaryButton label="End Session" variant="danger" onPress={() => void endSession()} />
            </>
          )}
        </View>
      </View>

      <ActionConfirmModal
        visible={Boolean(pendingConfirmation)}
        action={pendingConfirmation?.action ?? null}
        reason={pendingConfirmation?.reason ?? ""}
        onApprove={() => void handleConfirmDecision(true)}
        onReject={() => void handleConfirmDecision(false)}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  container: { flex: 1, padding: 20, gap: 14 },
  topBar: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  stateLabel: { fontSize: 12, fontWeight: "700", letterSpacing: 1.4 },
  errorBanner: { padding: 12, borderRadius: 10 },
  errorText: { fontSize: 13 },
  transcriptWrap: { flex: 1 },
  controls: { gap: 10 },
  row: { flexDirection: "row", gap: 10 },
  flex: { flex: 1 },
});
