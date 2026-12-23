import { Platform } from "react-native";
import { dispatchMobileAction } from "../services/actionBridge";
import { isCapabilityAvailable } from "../native/capabilities";

describe("Platform capabilities & actionBridge", () => {
  afterEach(() => {
    Platform.OS = "android";
  });

  test("reports arbitrary tap/type as unsupported on iOS", async () => {
    Platform.OS = "ios";
    expect(isCapabilityAvailable("arbitrary_tap_type")).toBe(false);
    expect(isCapabilityAvailable("app_intents_shortcuts")).toBe(true);

    const res = await dispatchMobileAction({
      id: "a1",
      type: "tap",
      target: "Submit",
      requiresConfirmation: true,
    });
    expect(res.success).toBe(false);
    expect(res.unsupportedOnPlatform).toBe(true);
    expect(res.platform).toBe("ios");
  });

  test("allows open_url on iOS via Linking fallback", async () => {
    Platform.OS = "ios";
    const res = await dispatchMobileAction({
      id: "a2",
      type: "open_url",
      target: "https://vela.ai",
      requiresConfirmation: false,
    });
    expect(res.success).toBe(true);
    expect(res.verified).toBe(true);
  });

  test("rejects malformed URLs safely", async () => {
    const res = await dispatchMobileAction({
      id: "a3",
      type: "open_url",
      target: "not-a-valid-url",
      requiresConfirmation: false,
    });
    expect(res.success).toBe(false);
    expect(res.errorCode).toBe("INVALID_URL");
  });
});
