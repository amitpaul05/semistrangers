"use client";

import { AnimatePresence, motion } from "motion/react";

import { useStore } from "@/hooks/useStore";
import { SPRING } from "@/lib/motion";
import { stores } from "@/stores";

const HIDDEN = { y: -64, opacity: 0, scale: 0.92 };

export function Toast() {
  const { message } = useStore(stores.toast);
  return (
    <div
      aria-live="polite"
      className="safe-top pointer-events-none absolute inset-x-0 top-0 z-50 flex justify-center px-4"
    >
      <AnimatePresence mode="popLayout">
        {message && (
          <motion.p
            key={message}
            initial={HIDDEN}
            animate={{ y: 8, opacity: 1, scale: 1 }}
            exit={HIDDEN}
            transition={SPRING.pop}
            className="rounded-2xl bg-ink px-4 py-3 text-center text-[15px] font-medium leading-5 text-page shadow-lg"
          >
            {message}
          </motion.p>
        )}
      </AnimatePresence>
    </div>
  );
}
