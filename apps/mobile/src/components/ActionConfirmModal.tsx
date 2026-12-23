import React from "react";
import { Modal, StyleSheet, Text, View } from "react-native";
import type { MobileAction } from "@vela/shared-types";
import { RADIUS } from "../theme/tokens";
import { useTheme } from "../theme/ThemeContext";
import { PrimaryButton } from "./PrimaryButton";

interface ActionConfirmModalProps {
  visible: boolean;
  action: MobileAction | null;
  reason: string;
  onApprove: () => void;
  onReject: () => void;
}

export function ActionConfirmModal({
  visible,
  action,
  reason,
  onApprove,
  onReject,
}: ActionConfirmModalProps): React.JSX.Element {
  const { colors } = useTheme();

  return (
    <Modal visible={visible} transparent animationType="fade">
      <View style={styles.backdrop}>
        <View style={[styles.card, { backgroundColor: colors.surfaceElevated, borderColor: colors.border }]}>
          <Text style={[styles.kicker, { color: colors.warning }]}>CONFIRMATION REQUIRED</Text>
          <Text style={[styles.title, { color: colors.text }]}>
            {action ? `Allow "${action.type}" action?` : "Confirm Action"}
          </Text>
          <Text style={[styles.body, { color: colors.textMuted }]}>{reason}</Text>
          {action?.target ? (
            <View style={[styles.detailBox, { backgroundColor: colors.surface, borderColor: colors.border }]}>
              <Text style={[styles.detailLabel, { color: colors.textMuted }]}>Target</Text>
              <Text style={[styles.detailVal, { color: colors.text }]}>{action.target}</Text>
            </View>
          ) : null}
          <View style={styles.actions}>
            <View style={styles.flex}>
              <PrimaryButton label="Deny" variant="secondary" onPress={onReject} />
            </View>
            <View style={styles.flex}>
              <PrimaryButton label="Approve" variant="primary" onPress={onApprove} />
            </View>
          </View>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.65)",
    justifyContent: "center",
    padding: 20,
  },
  card: {
    borderRadius: RADIUS.lg,
    borderWidth: 1,
    padding: 20,
    gap: 12,
  },
  kicker: { fontSize: 11, fontWeight: "700", letterSpacing: 1 },
  title: { fontSize: 19, fontWeight: "700" },
  body: { fontSize: 14, lineHeight: 20 },
  detailBox: {
    padding: 12,
    borderRadius: RADIUS.sm,
    borderWidth: 1,
    gap: 2,
  },
  detailLabel: { fontSize: 11, fontWeight: "600" },
  detailVal: { fontSize: 14, fontWeight: "500" },
  actions: { flexDirection: "row", gap: 10, marginTop: 4 },
  flex: { flex: 1 },
});
