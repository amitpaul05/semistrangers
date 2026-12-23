"use client";

import { animate, motion, useMotionTemplate, useMotionValue } from "motion/react";
import { useEffect, useRef } from "react";

import { Device } from "@/lib/device";
import { FADE, SPRING } from "@/lib/motion";

export interface Span {
  start: number;
  end: number;
}

interface StretchHighlightProps {
  target: Span | null;
  axis?: "x" | "y";
  className: string;
  radius: number;
  /** Space kept free around the highlight. */
  inset?: number;
}

/** Fills its parent and is cut to shape, so stretching never bends the corners. */
export function StretchHighlight({
  target,
  axis = "y",
  className,
  radius,
  inset = 0,
}: StretchHighlightProps) {
  const start = useMotionValue(0);
  const end = useMotionValue(0);
  const shown = useRef(false);

  useEffect(() => {
    const appears = !shown.current;
    shown.current = !!target;
    if (!target) return;
    if (appears || Device.prefersReducedMotion) {
      start.jump(target.start);
      end.jump(target.end);
      return;
    }
    const forward = target.start > start.get();
    animate(start, target.start, forward ? SPRING.trail : SPRING.lead);
    animate(end, target.end, forward ? SPRING.lead : SPRING.trail);
  }, [target, start, end]);

  // As text, because useMotionTemplate leaves out a plain 0.
  const gap = `${inset}px`;
  const vertical = useMotionTemplate`inset(calc(${start}px + ${gap}) ${gap} calc(100% - ${end}px + ${gap}) round ${radius}px)`;
  const horizontal = useMotionTemplate`inset(${gap} calc(100% - ${end}px + ${gap}) ${gap} calc(${start}px + ${gap}) round ${radius}px)`;

  return (
    <motion.div
      aria-hidden
      initial={false}
      animate={{ opacity: target ? 1 : 0 }}
      transition={FADE}
      style={{ clipPath: axis === "y" ? vertical : horizontal }}
      className={`pointer-events-none absolute inset-0 ${className}`}
    />
  );
}
