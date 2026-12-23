import { create } from "zustand";
import type { UserProfile } from "@vela/shared-types";

interface AuthState {
  token: string | null;
  user: UserProfile | null;
  hasOnboarded: boolean;
  setAuth: (token: string, user: UserProfile) => void;
  updateProfile: (user: UserProfile) => void;
  completeOnboarding: () => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: null,
  user: null,
  hasOnboarded: false,
  setAuth: (token, user) => set({ token, user, hasOnboarded: true }),
  updateProfile: (user) => set({ user }),
  completeOnboarding: () => set({ hasOnboarded: true }),
  logout: () => set({ token: null, user: null }),
}));
