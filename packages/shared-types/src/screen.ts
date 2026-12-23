export interface ScreenProcessingConfig {
  maxFramesPerSecond: number;
  maxImageDimension: number;
  imageFormat: "jpeg";
  jpegQuality: number;
  adaptiveSampling: boolean;
  discardDuplicateFrames: boolean;
  diffThreshold: number;
  minIntervalMs: number;
  maxIntervalMs: number;
}

export const DEFAULT_SCREEN_CONFIG: ScreenProcessingConfig = {
  maxFramesPerSecond: 2,
  maxImageDimension: 1280,
  imageFormat: "jpeg",
  jpegQuality: 75,
  adaptiveSampling: true,
  discardDuplicateFrames: true,
  diffThreshold: 0.04,
  minIntervalMs: 500,
  maxIntervalMs: 4000,
};

export interface ScreenFrameMetadata {
  sequence: number;
  width: number;
  height: number;
  capturedAtMs: number;
  source: "android_media_projection" | "ios_replaykit" | "manual";
  appPackage?: string;
  changeScore?: number;
  redactedRegions?: number;
}
