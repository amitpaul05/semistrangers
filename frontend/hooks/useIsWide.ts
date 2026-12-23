"use client";

import { useSyncExternalStore } from "react";

/** Same condition as the `wide` variant in globals.css. */
const WIDE = "(min-width: 768px) and (min-height: 500px)";

const subscribe = (onChange: () => void) => {
  const query = window.matchMedia(WIDE);
  query.addEventListener("change", onChange);
  return () => query.removeEventListener("change", onChange);
};

/** True on desktops and tablets, which show the list and the chat side by side. */
export function useIsWide(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => window.matchMedia(WIDE).matches,
    () => false,
  );
}
