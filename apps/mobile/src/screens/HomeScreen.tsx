import React from "react";
import { Platform, Pressable, SafeAreaView, ScrollView, StyleSheet, Text, View } from "react-native";
import type { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { useNavigation } from "@react-navigation/native";
import { useTheme } from "../theme/ThemeContext";
import { useAuthStore } from "../store/useAuthStore";
import { useSessionStore } from "../store/useSessionStore";
import { PrimaryButton } from "../components/PrimaryButton";
import { RADIUS } from "../theme/tokens";
import type { RootStackParamList } from "../navigation/RootNavigator";

export function HomeScreen(): React.JSX.Element {
  const { colors } = useTheme();
  const navigation = useNavigation<NativeStackNavigationProp<RootStackParamList>>();
  const user = useAuthStore((s) => s.user);
  const screenSharing = useSessionStore((s) => s.screenSharingActive);
  const micActive = useSessionStore((s) => s.microphoneActive);

  const quickLinks: Array<{ label: string; subtitle: string; route: keyof RootStackParamList }> = [
    { label: "Cross-app actions", subtitle: "Control accessible screens with Vela", route: "TaskControl" },
    { label: "Screen Share Setup", subtitle: "Consent & OS permissions", route: "ScreenPermission" },
    { label: "Memory Controls", subtitle: "Review, add, or delete facts", route: "MemorySettings" },
    { label: "AI Providers", subtitle: "Gemini, OpenAI, or Local", route: "ProviderSettings" },
    { label: "Privacy & Capabilities", subtitle: `${Platform.OS.toUpperCase()} matrix`, route: "PrivacyPermissions" },
  ];

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.header}>
          <Text style={[styles.kicker, { color: colors.textMuted }]}>VELA ASSISTANT</Text>
          <Text style={[styles.greeting, { color: colors.text }]}>
            Hello{user?.fullName ? `, ${user.fullName.split(" ")[0]}` : ""}
          </Text>
        </View>

        <View style={[styles.heroCard, { backgroundColor: colors.surface, borderColor: colors.border }]}>
          <Text style={[styles.heroTitle, { color: colors.text }]}>Live Multimodal Session</Text>
          <Text style={[styles.heroBody, { color: colors.textMuted }]}>
            Start a continuous voice session and optionally broadcast your screen. You can interrupt Vela anytime.
          </Text>
          <View style={styles.statusRow}>
            <Text style={[styles.pill, { color: micActive ? colors.success : colors.textMuted, backgroundColor: colors.surfaceElevated }]}>
              Mic: {micActive ? "Active" : "Off"}
            </Text>
            <Text style={[styles.pill, { color: screenSharing ? colors.accent : colors.textMuted, backgroundColor: colors.surfaceElevated }]}>
              Screen: {screenSharing ? "Sharing" : "Off"}
            </Text>
          </View>
          <PrimaryButton
            label="Start Live Conversation"
            onPress={() => navigation.navigate("LiveConversation")}
          />
        </View>

        <View style={styles.grid}>
          {quickLinks.map((item) => (
            <Pressable
              key={item.route}
              onPress={() => navigation.navigate(item.route)}
              style={[styles.tile, { backgroundColor: colors.surface, borderColor: colors.border }]}
            >
              <Text style={[styles.tileTitle, { color: colors.text }]}>{item.label}</Text>
              <Text style={[styles.tileSub, { color: colors.textMuted }]}>{item.subtitle}</Text>
            </Pressable>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { padding: 20, gap: 20 },
  header: { gap: 4 },
  kicker: { fontSize: 11, fontWeight: "700", letterSpacing: 1.4 },
  greeting: { fontSize: 30, fontWeight: "800", letterSpacing: -0.5 },
  heroCard: { borderRadius: RADIUS.lg, borderWidth: 1, padding: 20, gap: 14 },
  heroTitle: { fontSize: 20, fontWeight: "700" },
  heroBody: { fontSize: 14, lineHeight: 20 },
  statusRow: { flexDirection: "row", gap: 8 },
  pill: { fontSize: 12, fontWeight: "600", paddingHorizontal: 10, paddingVertical: 5, borderRadius: RADIUS.full, overflow: "hidden" },
  grid: { gap: 10 },
  tile: { borderRadius: RADIUS.md, borderWidth: 1, padding: 16, gap: 4 },
  tileTitle: { fontSize: 16, fontWeight: "600" },
  tileSub: { fontSize: 13 },
});
