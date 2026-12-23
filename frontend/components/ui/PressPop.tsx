"use client";

import { motion } from "motion/react";
import type { ReactNode } from "react";

import { SPRING } from "@/lib/motion";

const POP = { pressed: { scale: 0.6 } };

/** Shrinks and springs back inside a button that has whileTap="pressed". */
export function PressPop({ children }: { children: ReactNode }) {
  return (
    <motion.span variants={POP} transition={SPRING.squash} className="flex">
      {children}
    </motion.span>
  );
}
