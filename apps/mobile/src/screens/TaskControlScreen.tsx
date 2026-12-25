import React, { useCallback, useEffect, useState } from "react";
import {
  AppState,
  Platform,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { PrimaryButton } from "../components/PrimaryButton";
import { VelaAccessibility } from "../native/VelaAccessibility";
import { apiClient } from "../services/apiClient";
import { useAuthStore } from "../store/useAuthStore";
import { useSettingsStore } from "../store/useSettingsStore";
import { useTheme } from "../theme/ThemeContext";
import { RADIUS } from "../theme/tokens";

export function TaskControlScreen(): React.JSX.Element {
  const { colors } = useTheme();
  const token = useAuthStore((state) => state.token);
  const apiBaseUrl = useSettingsStore((state) => state.apiBaseUrl);
  const [accessibilityEnabled, setAccessibilityEnabled] = useState(false);
  const [overlayAllowed, setOverlayAllowed] = useState(false);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshPermissions = useCallback(async () => {
    if (Platform.OS !== "android") return;
    try {
      const [serviceEnabled, canDrawOverlays] = await Promise.all([
        VelaAccessibility.isServiceEnabled(),
        VelaAccessibility.canDrawOverlays(),
      ]);
      setAccessibilityEnabled(serviceEnabled);
      setOverlayAllowed(canDrawOverlays);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not check Android permissions.");
    }
  }, []);

  useEffect(() => {
    void refreshPermissions();
    const subscription = AppState.addEventListener("change", (state) => {
      if (state === "active") void refreshPermissions();
    });
    return () => subscription.remove();
  }, [refreshPermissions]);

  const startControls = async (): Promise<void> => {
    setBusy(true);
    setError(null);
    let sessionId: string | null = null;
    try {
      if (!token) throw new Error("Sign in again before starting cross-app controls.");
      const session = await apiClient.createSession({
        strategy: "modular_inference",
        reasoningProvider: "sarvam",
        visionProvider: "google",
        screenSharingConsent: false,
        microphoneConsent: false,
      });
      sessionId = session.id;
      await VelaAccessibility.startTaskControl(session.id, token, apiBaseUrl);
      setActiveSessionId(session.id);
    } catch (reason) {
      let message = reason instanceof Error ? reason.message : "Could not start cross-app controls.";
      if (sessionId) {
        try {
          await apiClient.endSession(sessionId);
        } catch (cleanupReason) {
          const cleanupMessage =
            cleanupReason instanceof Error ? cleanupReason.message : "unknown error";
          message += ` Session cleanup failed: ${cleanupMessage}`;
        }
      }
      setError(message);
    } finally {
      setBusy(false);
    }
  };

  const stopControls = async (): Promise<void> => {
    if (!activeSessionId) return;
    setBusy(true);
    setError(null);
    try {
      await VelaAccessibility.stopTaskControl();
      await apiClient.endSession(activeSessionId);
      setActiveSessionId(null);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not stop cross-app controls.");
    } finally {
      setBusy(false);
    }
  };

  const canStart = accessibilityEnabled && overlayAllowed && !activeSessionId;

  const openAccessibilitySettings = async (): Promise<void> => {
    try {
      await VelaAccessibility.openAccessibilitySettings();
      setError(null);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not open Accessibility settings.");
    }
  };

  const openOverlaySettings = async (): Promise<void> => {
    try {
      await VelaAccessibility.openOverlaySettings();
      setError(null);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not open overlay settings.");
    }
  };

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={[styles.title, { color: colors.text }]}>Cross-app screen actions</Text>
        <Text style={[styles.body, { color: colors.textMuted }]}>
          Vela uses Android Accessibility to read visible, non-editable UI labels and perform actions.
          Password and editable-field contents are excluded. Sensitive actions pause for your approval.
        </Text>

        <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
          <Text style={[styles.row, { color: colors.text }]}>
            Accessibility service: {accessibilityEnabled ? "Enabled" : "Not enabled"}
          </Text>
          <PrimaryButton
            label="Open Accessibility settings"
            variant="secondary"
            onPress={() => void openAccessibilitySettings()}
          />
          <Text style={[styles.row, { color: colors.text }]}>
            Display over other apps: {overlayAllowed ? "Allowed" : "Not allowed"}
          </Text>
          <PrimaryButton
            label="Open overlay permission"
            variant="secondary"
            onPress={() => void openOverlaySettings()}
          />
        </View>

        <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
          <Text style={[styles.sectionTitle, { color: colors.text }]}>Using the floating control</Text>
          <Text style={[styles.body, { color: colors.textMuted }]}>
            Start controls here, open the app you want to use, then tap the Vela bubble. Enter one task;
            Vela will inspect the accessible screen and ask before sensitive actions. Stop controls here
            when finished.
          </Text>
          {activeSessionId ? (
            <PrimaryButton
              label="Stop cross-app controls"
              variant="danger"
              loading={busy}
              onPress={() => void stopControls()}
            />
          ) : (
            <PrimaryButton
              label="Start cross-app controls"
              loading={busy}
              disabled={!canStart}
              onPress={() => void startControls()}
            />
          )}
        </View>

        {Platform.OS !== "android" ? (
          <Text style={[styles.error, { color: colors.warning }]}>
            Cross-app control is currently available only on Android.
          </Text>
        ) : null}
        {error ? <Text style={[styles.error, { color: colors.danger }]}>{error}</Text> : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { padding: 20, gap: 16 },
  title: { fontSize: 24, fontWeight: "700" },
  body: { fontSize: 14, lineHeight: 20 },
  card: { borderWidth: 1, borderRadius: RADIUS.md, padding: 16, gap: 12 },
  row: { fontSize: 14, fontWeight: "600" },
  sectionTitle: { fontSize: 16, fontWeight: "700" },
  error: { fontSize: 13 },
});
