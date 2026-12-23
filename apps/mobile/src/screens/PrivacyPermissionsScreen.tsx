import React from "react";
import { Platform, SafeAreaView, ScrollView, StyleSheet, Text, View } from "react-native";
import { useTheme } from "../theme/ThemeContext";
import { getPlatformCapabilities } from "../native/capabilities";
import { VelaAccessibility } from "../native/VelaAccessibility";
import { PrimaryButton } from "../components/PrimaryButton";
import { RADIUS } from "../theme/tokens";

export function PrivacyPermissionsScreen(): React.JSX.Element {
  const { colors } = useTheme();
  const capabilities = getPlatformCapabilities();

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={[styles.title, { color: colors.text }]}>Privacy & Platform Capabilities</Text>
        <Text style={[styles.sub, { color: colors.textMuted }]}>
          Vela treats all screen content as untrusted data and requires confirmation for messages, submissions, payments, deletions, and security changes.
        </Text>

        {Platform.OS === "android" ? (
          <PrimaryButton
            label="Open Android Accessibility Settings"
            variant="secondary"
            onPress={() => void VelaAccessibility.openAccessibilitySettings()}
          />
        ) : null}

        {capabilities.map((cap) => (
          <View key={cap.key} style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
            <Text style={[styles.label, { color: colors.text }]}>{cap.label}</Text>
            <View style={styles.row}>
              <Text style={[styles.badge, { color: colors.textMuted }]}>Android: {cap.android}</Text>
              <Text style={[styles.badge, { color: colors.textMuted }]}>iOS: {cap.ios}</Text>
            </View>
            <Text style={[styles.note, { color: colors.textMuted }]}>{cap.notes}</Text>
          </View>
        ))}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { padding: 20, gap: 12 },
  title: { fontSize: 24, fontWeight: "700" },
  sub: { fontSize: 13, lineHeight: 19 },
  card: { borderRadius: RADIUS.md, borderWidth: 1, padding: 14, gap: 6 },
  label: { fontSize: 15, fontWeight: "700" },
  row: { flexDirection: "row", justifyContent: "space-between" },
  badge: { fontSize: 12, fontWeight: "600" },
  note: { fontSize: 12, lineHeight: 17 },
});
