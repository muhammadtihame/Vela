import { NativeModules, Platform } from "react-native";

export interface ScreenCaptureStatus {
  active: boolean;
  permissionGranted: boolean;
  source: "android_media_projection" | "ios_replaykit" | "unavailable";
  framesCaptured: number;
}

export interface ScreenCaptureNativeInterface {
  requestPermission(): Promise<boolean>;
  startCapture(config: {
    sessionId: string;
    uploadUrl: string;
    accessToken: string;
    maxFps: number;
    maxDimension: number;
    jpegQuality: number;
  }): Promise<boolean>;
  stopCapture(): Promise<boolean>;
  getStatus(): Promise<ScreenCaptureStatus>;
  showBroadcastPicker?(): Promise<void>;
}

const Native = NativeModules.VelaScreenCapture as ScreenCaptureNativeInterface | undefined;

export const VelaScreenCapture = {
  isLinked(): boolean {
    return Boolean(Native);
  },

  async requestPermission(): Promise<boolean> {
    if (!Native) {
      throw new Error(
        `VelaScreenCapture native module is not linked on ${Platform.OS}. Build and run on a physical device.`
      );
    }
    return Native.requestPermission();
  },

  async startCapture(config: {
    sessionId: string;
    uploadUrl: string;
    accessToken: string;
    maxFps: number;
    maxDimension: number;
    jpegQuality: number;
  }): Promise<boolean> {
    if (!Native) {
      throw new Error(
        `VelaScreenCapture native module is not linked on ${Platform.OS}. Screen sharing requires native MediaProjection (Android) or ReplayKit (iOS).`
      );
    }
    return Native.startCapture(config);
  },

  async stopCapture(): Promise<boolean> {
    if (!Native) {
      return false;
    }
    return Native.stopCapture();
  },

  async showIosBroadcastPicker(): Promise<void> {
    if (Platform.OS === "ios" && Native?.showBroadcastPicker) {
      await Native.showBroadcastPicker();
    }
  },

  async getStatus(): Promise<ScreenCaptureStatus> {
    if (!Native) {
      return {
        active: false,
        permissionGranted: false,
        source: "unavailable",
        framesCaptured: 0,
      };
    }
    return Native.getStatus();
  },
};
