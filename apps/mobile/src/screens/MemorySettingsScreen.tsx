import React, { useEffect, useState } from "react";
import { FlatList, Pressable, SafeAreaView, StyleSheet, Text, TextInput, View } from "react-native";
import { useTheme } from "../theme/ThemeContext";
import { useMemoryStore } from "../store/useMemoryStore";
import { apiClient } from "../services/apiClient";
import { PrimaryButton } from "../components/PrimaryButton";
import { RADIUS } from "../theme/tokens";

export function MemorySettingsScreen(): React.JSX.Element {
  const { colors } = useTheme();
  const { records, setRecords, addRecord, removeRecord } = useMemoryStore();
  const [content, setContent] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void apiClient.listMemories().then(setRecords).catch(() => {});
  }, [setRecords]);

  const handleAdd = async (): Promise<void> => {
    if (!content.trim()) {
      return;
    }
    setError(null);
    try {
      const created = await apiClient.createMemory("preference", content.trim());
      addRecord(created);
      setContent("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save memory");
    }
  };

  const handleDelete = async (id: string): Promise<void> => {
    await apiClient.deleteMemory(id);
    removeRecord(id);
  };

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: colors.background }]}>
      <View style={styles.content}>
        <Text style={[styles.title, { color: colors.text }]}>Memory Controls</Text>
        <Text style={[styles.sub, { color: colors.textMuted }]}>
          Encrypted at rest. Sensitive credentials and payment details are blocked automatically.
        </Text>

        <View style={styles.addBox}>
          <TextInput
            value={content}
            onChangeText={setContent}
            placeholder="Add a preference or fact Vela may remember..."
            placeholderTextColor={colors.textMuted}
            style={[styles.input, { backgroundColor: colors.surface, borderColor: colors.border, color: colors.text }]}
          />
          {error ? <Text style={{ color: colors.danger, fontSize: 12 }}>{error}</Text> : null}
          <PrimaryButton label="Save Memory" onPress={() => void handleAdd()} />
        </View>

        <FlatList
          data={records}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.list}
          renderItem={({ item }) => (
            <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
              <Text style={[styles.cat, { color: colors.accent }]}>{item.category.toUpperCase()}</Text>
              <Text style={[styles.body, { color: colors.text }]}>{item.content}</Text>
              <Pressable onPress={() => void handleDelete(item.id)}>
                <Text style={[styles.del, { color: colors.danger }]}>Delete</Text>
              </Pressable>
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
  sub: { fontSize: 13 },
  addBox: { gap: 10 },
  input: { height: 48, borderRadius: RADIUS.md, borderWidth: 1, paddingHorizontal: 14, fontSize: 14 },
  list: { gap: 10, paddingTop: 6 },
  card: { borderRadius: RADIUS.md, borderWidth: 1, padding: 14, gap: 6 },
  cat: { fontSize: 10, fontWeight: "700", letterSpacing: 1 },
  body: { fontSize: 14 },
  del: { fontSize: 12, fontWeight: "600", marginTop: 4 },
});
