import React from "react";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { useTheme } from "../theme/ThemeContext";
import { useAuthStore } from "../store/useAuthStore";
import { WelcomeScreen } from "../screens/WelcomeScreen";
import { HomeScreen } from "../screens/HomeScreen";
import { LiveConversationScreen } from "../screens/LiveConversationScreen";
import { ScreenPermissionScreen } from "../screens/ScreenPermissionScreen";
import { HistoryScreen } from "../screens/HistoryScreen";
import { MemorySettingsScreen } from "../screens/MemorySettingsScreen";
import { ProviderSettingsScreen } from "../screens/ProviderSettingsScreen";
import { PrivacyPermissionsScreen } from "../screens/PrivacyPermissionsScreen";
import { ProfileSettingsScreen } from "../screens/ProfileSettingsScreen";
import { TaskControlScreen } from "../screens/TaskControlScreen";

export type RootStackParamList = {
  Welcome: undefined;
  MainTabs: undefined;
  LiveConversation: undefined;
  TaskControl: undefined;
  ScreenPermission: undefined;
  MemorySettings: undefined;
  ProviderSettings: undefined;
  PrivacyPermissions: undefined;
};

const Stack = createNativeStackNavigator<RootStackParamList>();
const Tab = createBottomTabNavigator();

function MainTabs(): React.JSX.Element {
  const { colors } = useTheme();
  return (
    <Tab.Navigator
      screenOptions={{
        headerShown: false,
        tabBarStyle: { backgroundColor: colors.surface, borderTopColor: colors.border },
        tabBarActiveTintColor: colors.accent,
        tabBarInactiveTintColor: colors.textMuted,
      }}
    >
      <Tab.Screen name="Home" component={HomeScreen} />
      <Tab.Screen name="History" component={HistoryScreen} />
      <Tab.Screen name="Profile" component={ProfileSettingsScreen} />
    </Tab.Navigator>
  );
}

export function RootNavigator(): React.JSX.Element {
  const { colors } = useTheme();
  const token = useAuthStore((s) => s.token);

  return (
    <Stack.Navigator
      screenOptions={{
        headerStyle: { backgroundColor: colors.surface },
        headerTintColor: colors.text,
        contentStyle: { backgroundColor: colors.background },
      }}
    >
      {!token ? (
        <Stack.Screen name="Welcome" component={WelcomeScreen} options={{ headerShown: false }} />
      ) : (
        <>
          <Stack.Screen name="MainTabs" component={MainTabs} options={{ headerShown: false }} />
          <Stack.Screen name="LiveConversation" component={LiveConversationScreen} options={{ title: "Live" }} />
          <Stack.Screen name="TaskControl" component={TaskControlScreen} options={{ title: "Cross-app actions" }} />
          <Stack.Screen name="ScreenPermission" component={ScreenPermissionScreen} options={{ title: "Screen Share" }} />
          <Stack.Screen name="MemorySettings" component={MemorySettingsScreen} options={{ title: "Memory" }} />
          <Stack.Screen name="ProviderSettings" component={ProviderSettingsScreen} options={{ title: "AI Providers" }} />
          <Stack.Screen name="PrivacyPermissions" component={PrivacyPermissionsScreen} options={{ title: "Privacy" }} />
        </>
      )}
    </Stack.Navigator>
  );
}
