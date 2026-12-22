"use client";

import { type MouseEvent, type PointerEvent, useEffect, useRef } from "react";

const HOLD_MS = 350;
const MOVE_TOLERANCE_PX = 8;

/** Otherwise lifting the finger would tap whatever the long press has just opened. */
function ignoreFingerLift(): void {
  const done = new AbortController();
  const options = { capture: true, passive: false, signal: done.signal };
  window.addEventListener(
    "touchend",
    (event) => {
      event.preventDefault();
      done.abort();
    },
    options,
  );
  window.addEventListener("touchcancel", () => done.abort(), options);
}

export function useLongPress(onLongPress: () => void) {
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const start = useRef({ x: 0, y: 0 });

  const cancel = () => clearTimeout(timer.current);
  useEffect(() => () => clearTimeout(timer.current), []);

  return {
    onPointerDown: (event: PointerEvent) => {
      if (event.pointerType === "mouse") return;
      start.current = { x: event.clientX, y: event.clientY };
      cancel();
      timer.current = setTimeout(() => {
        if (event.pointerType === "touch") ignoreFingerLift();
        onLongPress();
      }, HOLD_MS);
    },
    onPointerMove: (event: PointerEvent) => {
      const { x, y } = start.current;
      if (Math.hypot(event.clientX - x, event.clientY - y) > MOVE_TOLERANCE_PX) cancel();
    },
    onPointerUp: cancel,
    onPointerCancel: cancel,
    onContextMenu: (event: MouseEvent) => {
      event.preventDefault();
      // Phones fire this in the middle of a long press, which the timer already covers.
      if ((event.nativeEvent as globalThis.PointerEvent).pointerType === "mouse") onLongPress();
    },
  };
}
