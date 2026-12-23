"use client";

import { motion } from "motion/react";

import { ActionRow } from "@/components/ui/ActionRow";
import { ListGroup } from "@/components/ui/ListGroup";
import { Sheet } from "@/components/ui/Sheet";
import { Clipboard } from "@/lib/clipboard";
import { SPRING } from "@/lib/motion";
import { stores } from "@/stores";
import { type Message, type Reaction, REACTIONS } from "@/stores/chat.store";

interface MessageActionsProps {
  message: Message | null;
  onClose: () => void;
}

const CHOICES = Object.entries(REACTIONS) as [Reaction, string][];
const TIME = new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" });

export function MessageActions({ message, onClose }: MessageActionsProps) {
  const act = (action: () => void) => () => {
    action();
    onClose();
  };

  return (
    <Sheet open={!!message} title={message ? TIME.format(message.sent_at) : ""} onClose={onClose}>
      {message && (
        <div className="raised-rows space-y-6">
          <div className="flex justify-between">
            {CHOICES.map(([reaction, emoji], index) => (
              <motion.button
                key={reaction}
                type="button"
                aria-label={reaction.replace("_", " ")}
                aria-pressed={message.my_reaction === reaction}
                initial={{ scale: 0.4, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                whileTap={{ scale: 1.25 }}
                transition={{ ...SPRING.pop, delay: index * 0.03 }}
                onClick={act(() => stores.chat.react(message, reaction))}
                className={`flex size-12 cursor-pointer items-center justify-center rounded-full text-[28px] ${
                  message.my_reaction === reaction ? "bg-lamp" : "bg-raised"
                }`}
              >
                {emoji}
              </motion.button>
            ))}
          </div>
          <ListGroup presses="slide">
            <ActionRow
              icon="reply"
              label="Reply"
              onPress={act(() => stores.chat.replyTo(message))}
            />
            <ActionRow
              icon="copy"
              label="Copy"
              onPress={act(() => void Clipboard.copy(message.text))}
            />
          </ListGroup>
        </div>
      )}
    </Sheet>
  );
}
