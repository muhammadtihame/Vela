import { Linking, NativeModules, Platform } from "react-native";
import type { ActionExecutionResult } from "@vela/shared-types";

interface IntentsNativeInterface {
  openUrl(url: string): Promise<boolean>;
  launchIntent(action: string, data?: string): Promise<boolean>;
  donateShortcut?(title: string, actionType: string): Promise<boolean>;
}

const Native = NativeModules.VelaIntents as IntentsNativeInterface | undefined;

export const VelaIntents = {
  async openUrl(actionId: string, url: string): Promise<ActionExecutionResult> {
    const platform = Platform.OS === "ios" ? "ios" : "android";
    try {
      const parsed = url.trim();
      if (!parsed.startsWith("https://") && !parsed.startsWith("http://") && !parsed.includes("://")) {
        return {
          actionId,
          success: false,
          verified: false,
          platform,
          errorCode: "INVALID_URL",
          message: `Refusing to open malformed URL: ${url}`,
        };
      }
      if (Native) {
        const opened = await Native.openUrl(parsed);
        return {
          actionId,
          success: opened,
          verified: opened,
          platform,
          message: opened ? `Opened ${parsed}` : `System declined to open ${parsed}`,
        };
      }
      const supported = await Linking.canOpenURL(parsed);
      if (!supported) {
        return {
          actionId,
          success: false,
          verified: false,
          platform,
          errorCode: "URL_NOT_SUPPORTED",
          message: `No handler registered for ${parsed}`,
        };
      }
      await Linking.openURL(parsed);
      return {
        actionId,
        success: true,
        verified: true,
        platform,
        message: `Opened ${parsed}`,
      };
    } catch (err) {
      return {
        actionId,
        success: false,
        verified: false,
        platform,
        errorCode: "OPEN_URL_FAILED",
        message: err instanceof Error ? err.message : String(err),
      };
    }
  },
};
