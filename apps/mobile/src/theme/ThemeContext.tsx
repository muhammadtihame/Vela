import React, { createContext, useContext, useMemo } from "react";
import { useColorScheme } from "react-native";
import { DARK_THEME, LIGHT_THEME, type ThemeColors } from "./tokens";
import { useSettingsStore } from "../store/useSettingsStore";

interface ThemeContextValue {
  colors: ThemeColors;
  isDark: boolean;
}

const ThemeContext = createContext<ThemeContextValue>({
  colors: DARK_THEME,
  isDark: true,
});

export function ThemeProvider({ children }: { children: React.ReactNode }): React.JSX.Element {
  const systemScheme = useColorScheme();
  const themeMode = useSettingsStore((s) => s.themeMode);

  const value = useMemo<ThemeContextValue>(() => {
    const isDark = themeMode === "system" ? systemScheme !== "light" : themeMode === "dark";
    return {
      colors: isDark ? DARK_THEME : LIGHT_THEME,
      isDark,
    };
  }, [systemScheme, themeMode]);

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme(): ThemeContextValue {
  return useContext(ThemeContext);
}
