"use client";

import { motion, useMotionValue } from "motion/react";
import { type ReactNode, useEffect, useLayoutEffect, useRef } from "react";

import { RubberBand } from "@/lib/rubber-band";

interface ElasticScrollProps {
  children: ReactNode;
  className?: string;
  /** Chats open at the newest message and stay there as more arrive. */
  followEnd?: boolean;
  /** Change it to glide to the end, even when scrolled far up. */
  jumpKey?: string;
}

export function ElasticScroll({
  children,
  className = "",
  followEnd = false,
  jumpKey,
}: ElasticScrollProps) {
  const scroller = useRef<HTMLDivElement>(null);
  const band = useRef<RubberBand | null>(null);
  const offset = useMotionValue(0);

  useLayoutEffect(() => {
    const rubberBand = new RubberBand(scroller.current!, offset, followEnd);
    band.current = rubberBand;
    return () => rubberBand.destroy();
  }, [offset, followEnd]);

  useLayoutEffect(() => band.current?.contentChanged());

  useEffect(() => {
    if (jumpKey) band.current?.scrollToEnd();
  }, [jumpKey]);

  return (
    <div
      ref={scroller}
      className="elastic-scroll relative min-h-0 flex-1 overflow-y-auto overflow-x-hidden"
    >
      <motion.div style={{ y: offset }} className={`elastic-content ${className}`}>
        {children}
      </motion.div>
    </div>
  );
}
