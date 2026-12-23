import { Platform } from "react-native";
import type { ActionExecutionResult, MobileAction } from "@vela/shared-types";
import { VelaAccessibility } from "../native/VelaAccessibility";
import { VelaIntents } from "../native/VelaIntents";

export async function dispatchMobileAction(action: MobileAction): Promise<ActionExecutionResult> {
  const platform = Platform.OS === "ios" ? "ios" : "android";

  switch (action.type) {
    case "open_url": {
      const url = String(action.target ?? action.payload?.url ?? "");
      return VelaIntents.openUrl(action.id, url);
    }
    case "tap": {
      const coords = action.payload?.coordinates as { x: number; y: number } | undefined;
      return VelaAccessibility.tap(action.id, action.target, coords?.x, coords?.y);
    }
    case "long_press": {
      const coords = action.payload?.coordinates as { x: number; y: number } | undefined;
      return VelaAccessibility.longPress(action.id, action.target, coords?.x, coords?.y);
    }
    case "scroll": {
      const direction = (action.payload?.direction as "up" | "down" | "left" | "right") ?? "down";
      return VelaAccessibility.scroll(action.id, direction);
    }
    case "type": {
      const value = String(action.payload?.value ?? "");
      return VelaAccessibility.typeText(action.id, value, action.target);
    }
    case "navigate": {
      const target = (action.target ?? "back") as "back" | "home" | "recents";
      if (target === "back" || target === "home" || target === "recents") {
        return VelaAccessibility.navigateGlobal(action.id, target);
      }
      return {
        actionId: action.id,
        success: false,
        verified: false,
        platform,
        errorCode: "UNKNOWN_NAVIGATION_TARGET",
        message: `Unsupported navigation target '${target}'.`,
      };
    }
    default:
      return {
        actionId: action.id,
        success: false,
        verified: false,
        platform,
        errorCode: "UNSUPPORTED_ACTION",
        message: `Unknown action type.`,
      };
  }
}
