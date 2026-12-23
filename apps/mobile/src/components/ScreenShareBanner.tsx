import React from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { RADIUS } from "../theme/tokens";
import { useTheme } from "../theme/ThemeContext";

interface ScreenShareBannerProps {
  active: boolean;
  onStop: () => void;
}

export function ScreenShareBanner({ active, onStop }: ScreenShareBannerProps): React.JSX.Element | null {
  const { colors } = useTheme();
  if (!active) {
    return null;
  }

  return (
    <View style={[styles.banner, { backgroundColor: colors.accentSoft, borderColor: colors.accent }]}>
      <View style={styles.row}>
        <View style={[styles.dot, { backgroundColor: colors.accent }]} />
        <Text style={[styles.label, { color: colors.text }]}>Screen sharing active</Text>
      </View>
      <Pressable onPress={onStop} style={[styles.stopBtn, { backgroundColor: colors.danger }]}>
        <Text style={styles.stopText}>Stop</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: RADIUS.md,
    borderWidth: 1,
  },
  row: { flexDirection: "row", alignItems: "center", gap: 8 },
  dot: { width: 8, height: 8, borderRadius: 4 },
  label: { fontSize: 13, fontWeight: "600" },
  stopBtn: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: RADIUS.sm },
  stopText: { color: "#FFFFFF", fontSize: 12, fontWeight: "700" },
});
