"use client";

import { useEffect, useEffectEvent } from "react";

/** The phone's back gesture asks first instead of throwing the chat away. */
export function useBackGuard(onBack: () => void): void {
  const handleBack = useEffectEvent(() => {
    window.history.pushState({ guarded: true }, "");
    onBack();
  });

  useEffect(() => {
    if (!window.history.state?.guarded) window.history.pushState({ guarded: true }, "");
    window.addEventListener("popstate", handleBack);
    return () => window.removeEventListener("popstate", handleBack);
  }, []);
}
