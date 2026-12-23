import React from "react";
import { FlatList, StyleSheet, Text, View } from "react-native";
import type { TranscriptEntry } from "@vela/shared-types";
import { RADIUS } from "../theme/tokens";
import { useTheme } from "../theme/ThemeContext";

export function TranscriptList({ entries }: { entries: TranscriptEntry[] }): React.JSX.Element {
  const { colors } = useTheme();

  if (entries.length === 0) {
    return (
      <View style={styles.empty}>
        <Text style={[styles.emptyText, { color: colors.textMuted }]}>
          Start speaking or share your screen to begin.
        </Text>
      </View>
    );
  }

  return (
    <FlatList
      data={entries}
      keyExtractor={(item) => item.id}
      contentContainerStyle={styles.list}
      renderItem={({ item }) => {
        const isUser = item.role === "user";
        return (
          <View
            style={[
              styles.bubble,
              {
                alignSelf: isUser ? "flex-end" : "flex-start",
                backgroundColor: isUser ? colors.accent : colors.surfaceElevated,
                borderColor: isUser ? "transparent" : colors.border,
              },
            ]}
          >
            <Text style={[styles.role, { color: isUser ? "rgba(255,255,255,0.75)" : colors.textMuted }]}>
              {isUser ? "You" : item.role === "system" ? "System" : "Vela"}
              {item.interrupted ? " · interrupted" : ""}
            </Text>
            <Text style={[styles.text, { color: isUser ? "#FFFFFF" : colors.text }]}>{item.text}</Text>
          </View>
        );
      }}
    />
  );
}

const styles = StyleSheet.create({
  empty: { flex: 1, alignItems: "center", justifyContent: "center", padding: 24 },
  emptyText: { fontSize: 14, textAlign: "center" },
  list: { gap: 10, paddingVertical: 8 },
  bubble: {
    maxWidth: "85%",
    borderRadius: RADIUS.md,
    borderWidth: 1,
    paddingHorizontal: 14,
    paddingVertical: 10,
    gap: 4,
  },
  role: { fontSize: 11, fontWeight: "600" },
  text: { fontSize: 14, lineHeight: 20 },
});
