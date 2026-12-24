"use client";

import { motion } from "motion/react";

import { Button } from "@/components/ui/Button";
import { useIsWide } from "@/hooks/useIsWide";
import { useStore } from "@/hooks/useStore";
import { SPRING } from "@/lib/motion";
import { stores } from "@/stores";
import type { ChatEnding } from "@/stores/chat.store";

interface EndedNoticeProps {
  ending: ChatEnding;
  name: string;
}

export function EndedNotice({ ending, name }: EndedNoticeProps) {
  const isWide = useIsWide();
  const { room } = useStore(stores.chat);
  const messages: Record<ChatEnding, string> = {
    me: "You ended the chat.",
    them: `${name} left. Nothing was kept, and this copy goes when you close it.`,
    disconnected: room?.notified
      ? `${name} didn't make it back in time.`
      : "The connection was lost for too long, so the chat ended.",
    replaced: "This chat moved to another window.",
  };

  return (
    <motion.div
      role="status"
      initial={{ y: 80, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={SPRING.screen}
      className="safe-bottom shrink-0 border-t border-line bg-card pt-4"
    >
      <div className="mx-auto max-w-lg space-y-4 px-4">
        <p className="text-center text-[15px] leading-5 text-soft">{messages[ending]}</p>
        <Button tone="primary" wide onClick={() => stores.chat.close()}>
          {isWide ? "Close chat" : "Back to friends"}
        </Button>
      </div>
    </motion.div>
  );
}
