"use client";

import { type RefObject, useEffect, useEffectEvent } from "react";

const FOCUSABLE = "button:not(:disabled), input, textarea, a[href]";

/** Moves focus into an open dialog, keeps Tab inside it, and gives focus back afterwards. */
export function useDialogFocus(
  panel: RefObject<HTMLElement | null>,
  open: boolean,
  onEscape?: () => void,
): void {
  const handleKey = useEffectEvent((event: KeyboardEvent) => {
    if (event.key === "Escape") onEscape?.();
    if (event.key !== "Tab" || !panel.current) return;
    const focusable = [...panel.current.querySelectorAll<HTMLElement>(FOCUSABLE)];
    const edge = event.shiftKey ? focusable[0] : focusable.at(-1);
    const atEdge = document.activeElement === edge || document.activeElement === panel.current;
    if (!edge || !atEdge) return;
    event.preventDefault();
    (event.shiftKey ? focusable.at(-1) : focusable[0])?.focus();
  });

  useEffect(() => {
    if (!open) return;
    const previous = document.activeElement;
    panel.current?.focus({ preventScroll: true });
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("keydown", handleKey);
      if (previous instanceof HTMLElement) previous.focus({ preventScroll: true });
    };
  }, [open, panel]);
}
