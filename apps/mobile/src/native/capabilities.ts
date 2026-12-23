import { Platform } from "react-native";
import { PLATFORM_CAPABILITY_MATRIX, type CapabilityEntry } from "@vela/shared-types";

export function getPlatformCapabilities(): CapabilityEntry[] {
  return PLATFORM_CAPABILITY_MATRIX;
}

export function getCurrentPlatform(): "android" | "ios" {
  return Platform.OS === "ios" ? "ios" : "android";
}

export function isCapabilityAvailable(key: string): boolean {
  const entry = PLATFORM_CAPABILITY_MATRIX.find((c) => c.key === key);
  if (!entry) {
    return false;
  }
  const status = Platform.OS === "ios" ? entry.ios : entry.android;
  return status !== "unsupported";
}
