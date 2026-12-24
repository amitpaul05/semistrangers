"use client";

import { motion } from "motion/react";
import { useEffect, useState } from "react";

import { FADE } from "@/lib/motion";

/** Short drops fix themselves before anyone needs to read about them. */
const EXPLAIN_AFTER_MS = 3_000;
const LONG_AFTER_MS = 120_000;

interface PartnerNoteProps {
  name: string;
  /** They have not joined yet, but were sent a notification. */
  notified?: boolean;
}

/** Shown while the other person's phone is locked, or their connection is gone. */
export function PartnerNote({ name, notified = false }: PartnerNoteProps) {
  const [stage, setStage] = useState<"quiet" | "explain" | "long">("quiet");

  useEffect(() => {
    const timers = [
      setTimeout(() => setStage("explain"), EXPLAIN_AFTER_MS),
      setTimeout(() => setStage("long"), LONG_AFTER_MS),
    ];
    return () => timers.forEach(clearTimeout);
  }, []);

  const text = () => {
    if (notified) return `We told ${name} you're here. They have 2 minutes to join.`;
    if (stage === "long") return `${name} isn't back yet. The chat is still waiting, or you can end it.`;
    return `${name} is reconnecting. The chat stays open, and they'll get your messages when they're back.`;
  };

  if (stage === "quiet" && !notified) return null;
  return (
    <motion.p
      key={text()}
      role="status"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={FADE}
      className="mx-auto max-w-72 pt-4 text-center text-[13px] leading-[18px] text-faint"
    >
      {text()}
    </motion.p>
  );
}
