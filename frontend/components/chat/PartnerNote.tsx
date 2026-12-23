"use client";

import { motion } from "motion/react";
import { useEffect, useState } from "react";

import { FADE } from "@/lib/motion";

/** Short drops fix themselves before anyone needs to read about them. */
const EXPLAIN_AFTER_MS = 3_000;
const LONG_AFTER_MS = 120_000;

/** Shown while the other person's phone is locked, or their connection is gone. */
export function PartnerNote({ name }: { name: string }) {
  const [stage, setStage] = useState<"quiet" | "explain" | "long">("quiet");

  useEffect(() => {
    const timers = [
      setTimeout(() => setStage("explain"), EXPLAIN_AFTER_MS),
      setTimeout(() => setStage("long"), LONG_AFTER_MS),
    ];
    return () => timers.forEach(clearTimeout);
  }, []);

  if (stage === "quiet") return null;
  return (
    <motion.p
      key={stage}
      role="status"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={FADE}
      className="mx-auto max-w-72 pt-4 text-center text-[13px] leading-[18px] text-faint"
    >
      {stage === "explain"
        ? `${name} is reconnecting. The chat stays open, and they'll get your messages when they're back.`
        : `${name} isn't back yet. The chat is still waiting, or you can end it.`}
    </motion.p>
  );
}
