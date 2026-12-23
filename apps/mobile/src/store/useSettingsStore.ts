import { create } from "zustand";
import type { ExecutionStrategy, ProviderInfo } from "@vela/shared-types";

interface SettingsState {
  apiBaseUrl: string;
  themeMode: "system" | "dark" | "light";
  activeStrategy: ExecutionStrategy;
  selectedRealtime: string;
  selectedVision: string;
  selectedReasoning: string;
  providers: ProviderInfo[];
  adaptiveSampling: boolean;
  maxFps: number;
  retentionDays: number;

  setApiBaseUrl: (url: string) => void;
  setThemeMode: (mode: "system" | "dark" | "light") => void;
  setProviders: (
    providers: ProviderInfo[],
    selection: {
      strategy: ExecutionStrategy;
      realtime: string;
      vision: string;
      reasoning: string;
    }
  ) => void;
  setAdaptiveSampling: (enabled: boolean) => void;
  setMaxFps: (fps: number) => void;
  setRetentionDays: (days: number) => void;
}

export const useSettingsStore = create<SettingsState>((set) => ({
  apiBaseUrl: "http://10.0.2.2:8000/api/v1",
  themeMode: "dark",
  activeStrategy: "native_realtime",
  selectedRealtime: "google",
  selectedVision: "google",
  selectedReasoning: "openai",
  providers: [],
  adaptiveSampling: true,
  maxFps: 2,
  retentionDays: 90,

  setApiBaseUrl: (apiBaseUrl) => set({ apiBaseUrl }),
  setThemeMode: (themeMode) => set({ themeMode }),
  setProviders: (providers, selection) =>
    set({
      providers,
      activeStrategy: selection.strategy,
      selectedRealtime: selection.realtime,
      selectedVision: selection.vision,
      selectedReasoning: selection.reasoning,
    }),
  setAdaptiveSampling: (adaptiveSampling) => set({ adaptiveSampling }),
  setMaxFps: (maxFps) => set({ maxFps }),
  setRetentionDays: (retentionDays) => set({ retentionDays }),
}));
