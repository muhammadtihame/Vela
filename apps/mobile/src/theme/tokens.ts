export interface ThemeColors {
  background: string;
  surface: string;
  surfaceElevated: string;
  border: string;
  text: string;
  textMuted: string;
  accent: string;
  accentSoft: string;
  accentText: string;
  danger: string;
  dangerSoft: string;
  success: string;
  successSoft: string;
  warning: string;
  warningSoft: string;
}

export const DARK_THEME: ThemeColors = {
  background: "#09090B",
  surface: "#121215",
  surfaceElevated: "#1B1B20",
  border: "#27272A",
  text: "#FAFAFA",
  textMuted: "#A1A1AA",
  accent: "#3B82F6",
  accentSoft: "rgba(59,130,246,0.16)",
  accentText: "#FFFFFF",
  danger: "#EF4444",
  dangerSoft: "rgba(239,68,68,0.16)",
  success: "#22C55E",
  successSoft: "rgba(34,197,94,0.16)",
  warning: "#F59E0B",
  warningSoft: "rgba(245,158,11,0.16)",
};

export const LIGHT_THEME: ThemeColors = {
  background: "#FFFFFF",
  surface: "#F4F4F5",
  surfaceElevated: "#FFFFFF",
  border: "#E4E4E7",
  text: "#09090B",
  textMuted: "#52525B",
  accent: "#2563EB",
  accentSoft: "rgba(37,99,235,0.10)",
  accentText: "#FFFFFF",
  danger: "#DC2626",
  dangerSoft: "rgba(220,38,38,0.10)",
  success: "#16A34A",
  successSoft: "rgba(22,163,74,0.10)",
  warning: "#D97706",
  warningSoft: "rgba(217,119,6,0.10)",
};

export const SPACING = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 32,
};

export const RADIUS = {
  sm: 8,
  md: 14,
  lg: 20,
  full: 999,
};
