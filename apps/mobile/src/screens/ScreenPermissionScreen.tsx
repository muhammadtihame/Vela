import React, { useState } from "react";
import { Platform, SafeAreaView, StyleSheet, Text, View } from "react-native";
import { useTheme } from "../theme/ThemeContext";
import { VelaScreenCapture } from "../native/VelaScreenCapture";
import { useSessionStore } from "../store/useSessionStore";
import { useSettingsStore } from "../store/useSettingsStore";
import { useAuthStore } from "../store/useAuthStore";
import { PrimaryButton } from "../components/PrimaryButton";
import { RADIUS } from "../theme/tokens";

export function ScreenPermissionScreen(): React.JSX.Element {
  const { colors } = useTheme();
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const activeSession = useSessionStore((s) => s.activeSession);
  const screenSharingActive = useSessionStore((s) => s.screenSharingActive);
  const setScreenSharingActive = useSessionStore((s) => s.setScreenSharingActive);
  const apiBaseUrl = useSettingsStore((s) => s.apiBaseUrl);
  const maxFps = useSettingsStore((s) => s.maxFps);
  const token = useAuthStore((s) => s.token);

  const handleRequestShare = async (): Promise<void> => {
    setLoading(true);
    setStatusMessage(null);
    try {
      if (Platform.OS === "ios") {
        await VelaScreenCapture.showIosBroadcastPicker();
        setStatusMessage("Use the system Broadcast Picker to begin ReplayKit screen sharing.");
        return;
      }
      const granted = await VelaScreenCapture.requestPermission();
      if (!granted) {
        setScreenSharingActive(false);
        setStatusMessage("Screen capture permission was denied.");
        return;
      }
      if (activeSession && token) {
        const started = await VelaScreenCapture.startCapture({
          sessionId: activeSession.id,
          uploadUrl: `${apiBaseUrl}/sessions/${activeSession.id}/frames`,
          accessToken: token,
          maxFps,
          maxDimension: 1280,
          jpegQuality: 75,
        });
        setScreenSharingActive(started);
        setStatusMessage(started ? "Screen sharing is active." : "Screen sharing did not start.");
      } else {
        setStatusMessage("Permission granted. Start a live session to begin streaming frames.");
      }
    } catch (err) {
      setScreenSharingActive(false);
      setStatusMessage(err instanceof Error ? err.message : "Unable to start screen capture.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: colors.background }]}>
      <View style={styles.content}>
        <Text style={[styles.title, { color: colors.text }]}>Screen Sharing Consent</Text>
        <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
          <Text style={[styles.body, { color: colors.text }]}>
            {Platform.OS === "android"
              ? "Android uses MediaProjection with a visible foreground service notification. Password and payment fields are skipped automatically."
              : "iOS uses ReplayKit Broadcast Upload Extension. You retain full OS control and can stop sharing from the red status indicator at any time."}
          </Text>
          <Text style={[styles.note, { color: colors.textMuted }]}>
            Frames are processed adaptively (max {maxFps} FPS, 1280px, JPEG 75%) and are never permanently stored by default.
          </Text>
        </View>

        {statusMessage ? (
          <View style={[styles.card, { backgroundColor: colors.surfaceElevated, borderColor: colors.border }]}>
            <Text style={[styles.body, { color: colors.text }]}>{statusMessage}</Text>
          </View>
        ) : null}

        <PrimaryButton
          label={screenSharingActive ? "Stop Screen Sharing" : "Grant & Start Screen Share"}
          variant={screenSharingActive ? "danger" : "primary"}
          loading={loading}
          onPress={() => {
            if (screenSharingActive) {
              void VelaScreenCapture.stopCapture().then(() => setScreenSharingActive(false));
            } else {
              void handleRequestShare();
            }
          }}
        />
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { padding: 20, gap: 16 },
  title: { fontSize: 24, fontWeight: "700" },
  card: { borderRadius: RADIUS.md, borderWidth: 1, padding: 16, gap: 8 },
  body: { fontSize: 14, lineHeight: 20 },
  note: { fontSize: 12, lineHeight: 18 },
});
