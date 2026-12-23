import React, { useEffect } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, View } from "react-native";
import { useTheme } from "../theme/ThemeContext";
import { useSettingsStore } from "../store/useSettingsStore";
import { apiClient } from "../services/apiClient";
import { RADIUS } from "../theme/tokens";

export function ProviderSettingsScreen(): React.JSX.Element {
  const { colors } = useTheme();
  const {
    providers,
    activeStrategy,
    selectedRealtime,
    setProviders,
  } = useSettingsStore();

  useEffect(() => {
    void apiClient
      .listProviders()
      .then((res) =>
        setProviders(res.providers, {
          strategy: res.activeStrategy,
          realtime: res.selectedRealtime,
          vision: res.selectedVision,
          reasoning: res.selectedReasoning,
        })
      )
      .catch(() => {});
  }, [setProviders]);

  const chooseProvider = async (providerId: string): Promise<void> => {
    const res = await apiClient.selectProviders({
      realtimeProvider: providerId === "local" ? undefined : providerId,
      visionProvider: providerId,
      reasoningProvider: providerId,
    });
    setProviders(res.providers, {
      strategy: res.activeStrategy,
      realtime: res.selectedRealtime,
      vision: res.selectedVision,
      reasoning: res.selectedReasoning,
    });
  };

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={[styles.title, { color: colors.text }]}>AI Providers</Text>
        <Text style={[styles.sub, { color: colors.textMuted }]}>
          Execution strategy: {activeStrategy} · Credentials stay strictly on the server.
        </Text>

        {providers.map((p) => {
          const isSelected = selectedRealtime === p.id;
          return (
            <Pressable
              key={p.id}
              onPress={() => void chooseProvider(p.id)}
              style={[
                styles.card,
                {
                  backgroundColor: colors.surface,
                  borderColor: isSelected ? colors.accent : colors.border,
                },
              ]}
            >
              <View style={styles.row}>
                <Text style={[styles.name, { color: colors.text }]}>{p.name}</Text>
                <Text style={{ color: p.available ? colors.success : colors.warning, fontSize: 12, fontWeight: "700" }}>
                  {p.available ? "READY" : "NEEDS KEY"}
                </Text>
              </View>
              <Text style={[styles.meta, { color: colors.textMuted }]}>
                Est. ${p.estimatedCostPerHourUsd.toFixed(2)}/hr · Latency: {p.latencyTier}
              </Text>
              <Text style={[styles.meta, { color: colors.textMuted }]}>
                Modalities: {p.modalities.join(", ")}
              </Text>
              {!p.available && p.availabilityReason ? (
                <Text style={[styles.reason, { color: colors.warning }]}>{p.availabilityReason}</Text>
              ) : null}
            </Pressable>
          );
        })}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { padding: 20, gap: 12 },
  title: { fontSize: 24, fontWeight: "700" },
  sub: { fontSize: 13 },
  card: { borderRadius: RADIUS.md, borderWidth: 1, padding: 16, gap: 6 },
  row: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  name: { fontSize: 16, fontWeight: "700" },
  meta: { fontSize: 12 },
  reason: { fontSize: 12 },
});
