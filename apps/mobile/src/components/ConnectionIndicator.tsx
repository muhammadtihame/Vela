import React from "react";
import { StyleSheet, Text, View } from "react-native";
import { useTheme } from "../theme/ThemeContext";

export function ConnectionIndicator({
  quality,
}: {
  quality: "excellent" | "good" | "poor" | "disconnected";
}): React.JSX.Element {
  const { colors } = useTheme();
  const color =
    quality === "excellent" || quality === "good"
      ? colors.success
      : quality === "poor"
        ? colors.warning
        : colors.danger;
  const label =
    quality === "excellent"
      ? "Connected"
      : quality === "good"
        ? "Good"
        : quality === "poor"
          ? "Reconnecting"
          : "Offline";

  return (
    <View style={styles.container}>
      <View style={[styles.dot, { backgroundColor: color }]} />
      <Text style={[styles.text, { color: colors.textMuted }]}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flexDirection: "row", alignItems: "center", gap: 6 },
  dot: { width: 7, height: 7, borderRadius: 4 },
  text: { fontSize: 12, fontWeight: "600" },
});
