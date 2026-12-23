import React, { useState } from "react";
import { SafeAreaView, StyleSheet, Text, TextInput, View } from "react-native";
import { useTheme } from "../theme/ThemeContext";
import { PrimaryButton } from "../components/PrimaryButton";
import { apiClient } from "../services/apiClient";
import { useAuthStore } from "../store/useAuthStore";
import { RADIUS } from "../theme/tokens";

export function WelcomeScreen(): React.JSX.Element {
  const { colors } = useTheme();
  const setAuth = useAuthStore((s) => s.setAuth);
  const [mode, setMode] = useState<"login" | "register">("register");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (): Promise<void> => {
    setError(null);
    setLoading(true);
    try {
      const auth =
        mode === "register"
          ? await apiClient.register(email, password, fullName || "Vela User")
          : await apiClient.login(email, password);
      setAuth(auth.accessToken, auth.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: colors.background }]}>
      <View style={styles.inner}>
        <View style={styles.header}>
          <Text style={[styles.brand, { color: colors.text }]}>Vela</Text>
          <Text style={[styles.subtitle, { color: colors.textMuted }]}>
            Your real-time multimodal mobile AI agent. Talk naturally, share your screen, and approve every sensitive action.
          </Text>
        </View>

        <View style={styles.form}>
          {mode === "register" ? (
            <TextInput
              placeholder="Full name"
              placeholderTextColor={colors.textMuted}
              value={fullName}
              onChangeText={setFullName}
              style={[styles.input, { backgroundColor: colors.surface, borderColor: colors.border, color: colors.text }]}
            />
          ) : null}
          <TextInput
            placeholder="Email address"
            placeholderTextColor={colors.textMuted}
            value={email}
            autoCapitalize="none"
            keyboardType="email-address"
            onChangeText={setEmail}
            style={[styles.input, { backgroundColor: colors.surface, borderColor: colors.border, color: colors.text }]}
          />
          <TextInput
            placeholder="Password (min 8 characters)"
            placeholderTextColor={colors.textMuted}
            value={password}
            secureTextEntry
            onChangeText={setPassword}
            style={[styles.input, { backgroundColor: colors.surface, borderColor: colors.border, color: colors.text }]}
          />
          {error ? <Text style={[styles.error, { color: colors.danger }]}>{error}</Text> : null}
          <PrimaryButton
            label={mode === "register" ? "Create Account" : "Sign In"}
            onPress={() => void handleSubmit()}
            loading={loading}
          />
          <PrimaryButton
            label={mode === "register" ? "Already have an account? Sign in" : "Need an account? Register"}
            variant="secondary"
            onPress={() => setMode(mode === "register" ? "login" : "register")}
          />
        </View>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  inner: { flex: 1, justifyContent: "center", padding: 24, gap: 32 },
  header: { gap: 10 },
  brand: { fontSize: 44, fontWeight: "800", letterSpacing: -1.5 },
  subtitle: { fontSize: 15, lineHeight: 22 },
  form: { gap: 12 },
  input: {
    height: 48,
    borderRadius: RADIUS.md,
    borderWidth: 1,
    paddingHorizontal: 14,
    fontSize: 15,
  },
  error: { fontSize: 13 },
});
