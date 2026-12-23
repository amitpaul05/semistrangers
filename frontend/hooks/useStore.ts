"use client";

import { useSyncExternalStore } from "react";

import type { Store } from "@/stores/store";

export function useStore<State extends object>(store: Store<State>): Readonly<State> {
  const snapshot = () => store.state;
  return useSyncExternalStore(store.subscribe, snapshot, snapshot);
}
