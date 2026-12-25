import { NativeModules, Platform } from "react-native";
import type { AccessibilityNodeSnapshot, ActionExecutionResult } from "@vela/shared-types";

interface AccessibilityNativeInterface {
  isServiceEnabled(): Promise<boolean>;
  openAccessibilitySettings(): Promise<void>;
  canDrawOverlays(): Promise<boolean>;
  openOverlaySettings(): Promise<void>;
  startTaskControl(sessionId: string, token: string, apiBaseUrl: string): Promise<void>;
  stopTaskControl(): Promise<void>;
  getUiTree(): Promise<AccessibilityNodeSnapshot[]>;
  tap(target: string | null, x: number | null, y: number | null): Promise<ActionExecutionResult>;
  longPress(target: string | null, x: number | null, y: number | null): Promise<ActionExecutionResult>;
  scroll(direction: "up" | "down" | "left" | "right"): Promise<ActionExecutionResult>;
  typeText(target: string | null, text: string): Promise<ActionExecutionResult>;
  navigateGlobal(action: "back" | "home" | "recents"): Promise<ActionExecutionResult>;
}

const Native = NativeModules.VelaAccessibility as AccessibilityNativeInterface | undefined;

export const VelaAccessibility = {
  isSupportedOnPlatform(): boolean {
    return Platform.OS === "android";
  },

  async isServiceEnabled(): Promise<boolean> {
    if (Platform.OS !== "android" || !Native) {
      return false;
    }
    return Native.isServiceEnabled();
  },

  async openAccessibilitySettings(): Promise<void> {
    if (Platform.OS === "android" && Native) {
      await Native.openAccessibilitySettings();
    }
  },

  async canDrawOverlays(): Promise<boolean> {
    if (Platform.OS !== "android" || !Native) {
      return false;
    }
    return Native.canDrawOverlays();
  },

  async openOverlaySettings(): Promise<void> {
    if (Platform.OS === "android" && Native) {
      await Native.openOverlaySettings();
    }
  },

  async startTaskControl(sessionId: string, token: string, apiBaseUrl: string): Promise<void> {
    if (Platform.OS !== "android" || !Native) {
      throw new Error("Cross-app task control is only available in the Android app.");
    }
    await Native.startTaskControl(sessionId, token, apiBaseUrl);
  },

  async stopTaskControl(): Promise<void> {
    if (Platform.OS === "android" && Native) {
      await Native.stopTaskControl();
    }
  },

  async getUiTree(): Promise<AccessibilityNodeSnapshot[]> {
    if (Platform.OS !== "android" || !Native) {
      return [];
    }
    return Native.getUiTree();
  },

  async tap(actionId: string, target?: string, x?: number, y?: number): Promise<ActionExecutionResult> {
    if (Platform.OS !== "android") {
      return {
        actionId,
        success: false,
        verified: false,
        unsupportedOnPlatform: true,
        platform: "ios",
        message: "iOS prohibits arbitrary taps inside third-party apps. Use App Intents or deep links.",
      };
    }
    if (!Native) {
      return {
        actionId,
        success: false,
        verified: false,
        platform: "android",
        errorCode: "MODULE_NOT_LINKED",
        message: "VelaAccessibility Kotlin module is not linked.",
      };
    }
    return Native.tap(target ?? null, x ?? null, y ?? null);
  },

  async longPress(
    actionId: string,
    target?: string,
    x?: number,
    y?: number
  ): Promise<ActionExecutionResult> {
    if (Platform.OS !== "android") {
      return {
        actionId,
        success: false,
        verified: false,
        unsupportedOnPlatform: true,
        platform: "ios",
        message: "Long-press automation is unavailable on iOS.",
      };
    }
    if (!Native) {
      return {
        actionId,
        success: false,
        verified: false,
        platform: "android",
        errorCode: "MODULE_NOT_LINKED",
        message: "VelaAccessibility Kotlin module is not linked.",
      };
    }
    return Native.longPress(target ?? null, x ?? null, y ?? null);
  },

  async scroll(
    actionId: string,
    direction: "up" | "down" | "left" | "right"
  ): Promise<ActionExecutionResult> {
    if (Platform.OS !== "android") {
      return {
        actionId,
        success: false,
        verified: false,
        unsupportedOnPlatform: true,
        platform: "ios",
        message: "Cross-app scrolling is unavailable on iOS.",
      };
    }
    if (!Native) {
      return {
        actionId,
        success: false,
        verified: false,
        platform: "android",
        errorCode: "MODULE_NOT_LINKED",
        message: "VelaAccessibility Kotlin module is not linked.",
      };
    }
    return Native.scroll(direction);
  },

  async typeText(
    actionId: string,
    text: string,
    target?: string
  ): Promise<ActionExecutionResult> {
    if (Platform.OS !== "android") {
      return {
        actionId,
        success: false,
        verified: false,
        unsupportedOnPlatform: true,
        platform: "ios",
        message: "Typing into third-party apps is unavailable on iOS.",
      };
    }
    if (!Native) {
      return {
        actionId,
        success: false,
        verified: false,
        platform: "android",
        errorCode: "MODULE_NOT_LINKED",
        message: "VelaAccessibility Kotlin module is not linked.",
      };
    }
    return Native.typeText(target ?? null, text);
  },

  async navigateGlobal(
    actionId: string,
    action: "back" | "home" | "recents"
  ): Promise<ActionExecutionResult> {
    if (Platform.OS !== "android") {
      return {
        actionId,
        success: false,
        verified: false,
        unsupportedOnPlatform: true,
        platform: "ios",
        message: "Global system navigation actions are unavailable on iOS.",
      };
    }
    if (!Native) {
      return {
        actionId,
        success: false,
        verified: false,
        platform: "android",
        errorCode: "MODULE_NOT_LINKED",
        message: "VelaAccessibility Kotlin module is not linked.",
      };
    }
    return Native.navigateGlobal(action);
  },
};
