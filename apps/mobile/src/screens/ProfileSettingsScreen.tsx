import React, { useState } from "react";
import { SafeAreaView, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useTheme } from "../theme/ThemeContext";
import { useAuthStore } from "../store/useAuthStore";
import { useSettingsStore } from "../store/useSettingsStore";
import { apiClient } from "../services/apiClient";
import { PrimaryButton } from "../components/PrimaryButton";
import { RADIUS } from "../theme/tokens";

export function ProfileSettingsScreen(): React.JSX.Element {
  const { colors } = useTheme();
  const { user, updateProfile, logout } = useAuthStore();
  const { themeMode, setThemeMode, apiBaseUrl, setApiBaseUrl } = useSettingsStore();
  const [fullName, setFullName] = useState(user?.fullName ?? "");
  const [phone, setPhone] = useState(user?.savedProfile?.phone ?? "");
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const handleSave = async (): Promise<void> => {
    const updated = await apiClient.updateProfile(fullName, {
      ...(user?.savedProfile ?? {}),
      phone,
    });
    updateProfile(updated);
    setSavedMsg("Profile saved.");
  };

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={[styles.title, { color: colors.text }]}>Profile & Account</Text>
        <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
          <Text style={[styles.label, { color: colors.textMuted }]}>Full Name</Text>
          <TextInput
            value={fullName}
            onChangeText={setFullName}
            style={[styles.input, { borderColor: colors.border, color: colors.text }]}
          />
          <Text style={[styles.label, { color: colors.textMuted }]}>Phone (for approved form filling)</Text>
          <TextInput
            value={phone}
            onChangeText={setPhone}
            style={[styles.input, { borderColor: colors.border, color: colors.text }]}
          />
          <Text style={[styles.label, { color: colors.textMuted }]}>Backend API URL</Text>
          <TextInput
            value={apiBaseUrl}
            onChangeText={setApiBaseUrl}
            autoCapitalize="none"
            style={[styles.input, { borderColor: colors.border, color: colors.text }]}
          />
          {savedMsg ? <Text style={{ color: colors.success, fontSize: 12 }}>{savedMsg}</Text> : null}
          <PrimaryButton label="Save Changes" onPress={() => void handleSave()} />
        </View>

        <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
          <Text style={[styles.label, { color: colors.textMuted }]}>Appearance ({themeMode})</Text>
          <View style={styles.row}>
            <PrimaryButton label="Dark" variant={themeMode === "dark" ? "primary" : "secondary"} onPress={() => setThemeMode("dark")} />
            <PrimaryButton label="Light" variant={themeMode === "light" ? "primary" : "secondary"} onPress={() => setThemeMode("light")} />
          </View>
        </View>

        <PrimaryButton label="Sign Out" variant="danger" onPress={logout} />
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { padding: 20, gap: 16 },
  title: { fontSize: 24, fontWeight: "700" },
  card: { borderRadius: RADIUS.md, borderWidth: 1, padding: 16, gap: 10 },
  label: { fontSize: 12, fontWeight: "600" },
  input: { height: 44, borderWidth: 1, borderRadius: RADIUS.sm, paddingHorizontal: 12, fontSize: 14 },
  row: { flexDirection: "row", gap: 10 },
});
