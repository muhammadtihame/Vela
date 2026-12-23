import { NativeModules, Platform } from "react-native";

interface AudioNativeInterface {
  requestMicrophonePermission(): Promise<boolean>;
  startRecording(config: { sampleRate: number; echoCancellation: boolean; noiseSuppression: boolean }): Promise<boolean>;
  stopRecording(): Promise<void>;
  setMuted(muted: boolean): Promise<void>;
  enqueuePlaybackChunk(base64Pcm16: string, sampleRate: number): Promise<void>;
  interruptPlayback(): Promise<void>;
}

const Native = NativeModules.VelaAudio as AudioNativeInterface | undefined;

export const VelaAudio = {
  isLinked(): boolean {
    return Boolean(Native);
  },

  async requestMicrophonePermission(): Promise<boolean> {
    if (!Native) {
      throw new Error(`VelaAudio native module is not linked on ${Platform.OS}.`);
    }
    return Native.requestMicrophonePermission();
  },

  async startStreaming(muted = false): Promise<boolean> {
    if (!Native) {
      throw new Error(`VelaAudio native module is not linked on ${Platform.OS}.`);
    }
    const ok = await Native.startRecording({
      sampleRate: 16000,
      echoCancellation: true,
      noiseSuppression: true,
    });
    if (ok && muted) {
      await Native.setMuted(true);
    }
    return ok;
  },

  async stopStreaming(): Promise<void> {
    if (Native) {
      await Native.stopRecording();
    }
  },

  async setMuted(muted: boolean): Promise<void> {
    if (Native) {
      await Native.setMuted(muted);
    }
  },

  async playChunk(base64Pcm16: string, sampleRate = 24000): Promise<void> {
    if (Native) {
      await Native.enqueuePlaybackChunk(base64Pcm16, sampleRate);
    }
  },

  async interruptPlayback(): Promise<void> {
    if (Native) {
      await Native.interruptPlayback();
    }
  },
};
