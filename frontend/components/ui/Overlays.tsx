"use client";

import { createContext, type ReactNode, useContext, useState } from "react";

const LayerContext = createContext<HTMLElement | null>(null);

/** Where sheets are drawn, so one opened from the sidebar still covers the whole window. */
export const useOverlayLayer = () => useContext(LayerContext);

export function Overlays({ children }: { children: ReactNode }) {
  const [layer, setLayer] = useState<HTMLElement | null>(null);
  return (
    <LayerContext value={layer}>
      {children}
      <div ref={setLayer} />
    </LayerContext>
  );
}
