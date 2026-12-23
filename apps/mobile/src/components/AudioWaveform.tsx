import React, { useEffect, useRef } from "react";
import { Animated, StyleSheet, View } from "react-native";
import type { ConversationState } from "@vela/shared-types";
import { useTheme } from "../theme/ThemeContext";

const BAR_COUNT = 7;

export function AudioWaveform({ state }: { state: ConversationState }): React.JSX.Element {
  const { colors } = useTheme();
  const bars = useRef(Array.from({ length: BAR_COUNT }, () => new Animated.Value(0.25))).current;

  useEffect(() => {
    const active = state === "listening" || state === "speaking" || state === "thinking";
    if (!active) {
      bars.forEach((b) =>
        Animated.timing(b, { toValue: 0.22, duration: 220, useNativeDriver: true }).start()
      );
      return;
    }

    const animations = bars.map((bar, idx) =>
      Animated.loop(
        Animated.sequence([
          Animated.timing(bar, {
            toValue: state === "speaking" ? 1 : state === "listening" ? 0.8 : 0.45,
            duration: 280 + idx * 65,
            useNativeDriver: true,
          }),
          Animated.timing(bar, {
            toValue: 0.2,
            duration: 280 + idx * 55,
            useNativeDriver: true,
          }),
        ])
      )
    );
    animations.forEach((a) => a.start());
    return () => animations.forEach((a) => a.stop());
  }, [bars, state]);

  const barColor =
    state === "speaking"
      ? colors.accent
      : state === "listening"
        ? colors.success
        : state === "thinking"
          ? colors.warning
          : state === "error"
            ? colors.danger
            : colors.textMuted;

  return (
    <View style={styles.container} accessibilityLabel={`Audio state ${state}`}>
      {bars.map((val, idx) => (
        <Animated.View
          key={idx}
          style={[
            styles.bar,
            {
              backgroundColor: barColor,
              transform: [{ scaleY: val }],
            },
          ]}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 7,
    height: 76,
  },
  bar: {
    width: 6,
    height: 64,
    borderRadius: 99,
  },
});
