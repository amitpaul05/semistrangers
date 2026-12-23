"use client";

import { type PointerEvent, type TouchEvent, useRef, useState } from "react";

import type { Span } from "@/components/ui/StretchHighlight";

/** Past this, browsers no longer count the touch as a tap. */
const SLIDE_AFTER_PX = 16;

type Point = { clientX: number; clientY: number };

const rowAt = (list: HTMLElement, { clientX, clientY }: Point) => {
  const row = document.elementFromPoint(clientX, clientY)?.closest("li");
  return row && list.contains(row) ? row : null;
};

const buttonOf = (row: HTMLElement | null) => row?.querySelector("button") ?? null;

/**
 * Follows the mouse or finger over a list's rows. With "slide", lifting the finger on
 * another row picks that one, as in iOS menus. With "tap", a moving finger scrolls.
 */
export function useRowPress(mode: "tap" | "slide") {
  const [target, setTarget] = useState<Span | null>(null);
  const touch = useRef({ x: 0, y: 0, slid: false });

  const show = (row: HTMLElement | null) => {
    const start = row?.offsetTop ?? 0;
    const end = start + (row?.offsetHeight ?? 0);
    setTarget((current) => {
      if (!row) return null;
      return current?.start === start && current.end === end ? current : { start, end };
    });
  };
  const clear = () => setTarget(null);

  return {
    target,
    handlers: {
      onPointerDown: (event: PointerEvent<HTMLElement>) => {
        if (event.pointerType === "mouse" || !event.isPrimary) return;
        touch.current = { x: event.clientX, y: event.clientY, slid: false };
        const row = rowAt(event.currentTarget, event);
        // A row's smaller buttons answer for themselves.
        const pressed = (event.target as Element).closest("button");
        show(pressed && pressed === buttonOf(row) ? row : null);
      },
      onPointerMove: (event: PointerEvent<HTMLElement>) => {
        if (event.pointerType !== "mouse") {
          const { x, y, slid } = touch.current;
          const moved = slid || Math.hypot(event.clientX - x, event.clientY - y) > SLIDE_AFTER_PX;
          if (!moved || !event.isPrimary) return;
          if (mode === "tap") {
            clear();
            return;
          }
          touch.current.slid = true;
        }
        show(rowAt(event.currentTarget, event));
      },
      onPointerUp: (event: PointerEvent<HTMLElement>) => {
        if (event.pointerType !== "mouse") clear();
      },
      onPointerCancel: () => {
        touch.current.slid = false;
        clear();
      },
      onPointerLeave: clear,
      onTouchEnd: (event: TouchEvent<HTMLElement>) => {
        if (!touch.current.slid) return;
        touch.current.slid = false;
        if (event.cancelable) event.preventDefault();
        buttonOf(rowAt(event.currentTarget, event.changedTouches[0]))?.click();
      },
    },
  };
}
