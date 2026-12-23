import React, { useEffect } from "react";
import { FlatList, SafeAreaView, StyleSheet, Text, View } from "react-native";
import { useTheme } from "../theme/ThemeContext";
import { useSessionStore } from "../store/useSessionStore";
import { apiClient } from "../services/apiClient";
import { RADIUS } from "../theme/tokens";

export function HistoryScreen(): React.JSX.Element {
  const { colors } = useTheme();
  const history = useSessionStore((s) => s.history);
  const addToHistory = useSessionStore((s) => s.addToHistory);

  useEffect(() => {
    void apiClient
      .listSessions()
      .then((sessions) => sessions.forEach(addToHistory))
      .catch(() => {});
  }, [addToHistory]);

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: colors.background }]}>
      <View style={styles.content}>
        <Text style={[styles.title, { color: colors.text }]}>Session History</Text>
        <FlatList
          data={history}
          keyExtractor={(item) => item.id}
          ListEmptyComponent={
            <Text style={[styles.empty, { color: colors.textMuted }]}>No sessions recorded yet.</Text>
          }
          contentContainerStyle={styles.list}
          renderItem={({ item }) => (
            <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
              <View style={styles.row}>
                <Text style={[styles.status, { color: colors.text }]}>{item.status.toUpperCase()}</Text>
                <Text style={[styles.cost, { color: colors.textMuted }]}>
                  ${item.estimatedCostUsd.toFixed(4)}
                </Text>
              </View>
              <Text style={[styles.meta, { color: colors.textMuted }]}>
                {item.strategy} · {item.framesProcessed}/{item.framesReceived} frames processed
              </Text>
              <Text style={[styles.meta, { color: colors.textMuted }]}>
                {new Date(item.createdAt).toLocaleString()}
              </Text>
            </View>
          )}
        />
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { flex: 1, padding: 20, gap: 12 },
  title: { fontSize: 24, fontWeight: "700" },
  empty: { fontSize: 14, marginTop: 20 },
  list: { gap: 10 },
  card: { borderRadius: RADIUS.md, borderWidth: 1, padding: 14, gap: 6 },
  row: { flexDirection: "row", justifyContent: "space-between" },
  status: { fontSize: 13, fontWeight: "700" },
  cost: { fontSize: 13, fontWeight: "600" },
  meta: { fontSize: 12 },
});
