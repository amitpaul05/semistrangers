"use client";

import { AnimatePresence, motion } from "motion/react";

import { useStore } from "@/hooks/useStore";
import { FADE } from "@/lib/motion";
import { stores } from "@/stores";
import type { Message } from "@/stores/chat.store";

const LABELS = { pending: "Sending", sent: "Sent", failed: "Not sent. Tap to try again" };

/** One line under your last message. Seen covers everything above it as well. */
export function MessageStatus({ message }: { message: Message }) {
  const { messages, seenId } = useStore(stores.chat);
  const position = (id: string | null) => messages.findIndex((other) => other.id === id);
  const seen = message.status === "sent" && position(seenId) >= position(message.id);
  const label = seen ? "Seen" : LABELS[message.status];

  return (
    <div className="relative h-[22px] pt-1 text-right text-[13px] leading-[18px]">
      <AnimatePresence initial={false}>
        <motion.div
          key={label}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={FADE}
          className="absolute right-1"
        >
          {message.status === "failed" ? (
            <button
              type="button"
              onClick={() => stores.chat.retry(message)}
              className="hit-area cursor-pointer font-medium text-danger"
            >
              {label}
            </button>
          ) : (
            <span className="text-faint">{label}</span>
          )}
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
