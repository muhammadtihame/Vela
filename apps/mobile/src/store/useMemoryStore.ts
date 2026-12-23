import { create } from "zustand";
import type { MemoryRecord } from "@vela/shared-types";

interface MemoryState {
  records: MemoryRecord[];
  loading: boolean;
  setRecords: (records: MemoryRecord[]) => void;
  addRecord: (record: MemoryRecord) => void;
  removeRecord: (id: string) => void;
  setLoading: (loading: boolean) => void;
}

export const useMemoryStore = create<MemoryState>((set) => ({
  records: [],
  loading: false,
  setRecords: (records) => set({ records }),
  addRecord: (record) => set((s) => ({ records: [record, ...s.records] })),
  removeRecord: (id) => set((s) => ({ records: s.records.filter((r) => r.id !== id) })),
  setLoading: (loading) => set({ loading }),
}));
