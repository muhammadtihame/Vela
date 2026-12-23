export const Platform = {
  OS: "android" as "android" | "ios",
  select<T>(obj: { android?: T; ios?: T; default?: T }): T | undefined {
    return obj[Platform.OS] ?? obj.default;
  },
};

export const NativeModules: Record<string, unknown> = {};

export const Linking = {
  canOpenURL: async () => true,
  openURL: async () => true,
};
