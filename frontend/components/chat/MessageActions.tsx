"use client";

import { motion } from "motion/react";
import { useCallback, useEffect, useRef, useState } from "react";

import { ActionRow } from "@/components/ui/ActionRow";
import { ListGroup } from "@/components/ui/ListGroup";
import { PressPop } from "@/components/ui/PressPop";
import { Sheet } from "@/components/ui/Sheet";
import { type Span, StretchHighlight } from "@/components/ui/StretchHighlight";
import { useStore } from "@/hooks/useStore";
import { Clipboard } from "@/lib/clipboard";
import { Device } from "@/lib/device";
import { SPRING } from "@/lib/motion";
import { stores } from "@/stores";
import { type Message, type Reaction, REACTIONS } from "@/stores/chat.store";

interface MessageActionsProps {
  message: Message | null;
  onClose: () => void;
}

const CHOICES = Object.entries(REACTIONS) as [Reaction, string][];
const TIME = new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" });
/** Long enough to see the circle reach the new reaction. */
const CLOSE_AFTER_MS = 300;

export function MessageActions({ message, onClose }: MessageActionsProps) {
  const act = (action: () => void) => () => {
    action();
    onClose();
  };

  return (
    <Sheet open={!!message} title={message ? TIME.format(message.sent_at) : ""} onClose={onClose}>
      {message && (
        <div className="raised-rows space-y-6">
          <ReactionPicker key={message.id} messageId={message.id} onDone={onClose} />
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

function ReactionPicker({ messageId, onDone }: { messageId: string; onDone: () => void }) {
  const { messages } = useStore(stores.chat);
  const message = messages.find(({ id }) => id === messageId);
  const [spans, setSpans] = useState<Span[]>([]);
  const chosen = CHOICES.findIndex(([reaction]) => reaction === message?.my_reaction);
  const closing = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(closing.current), []);

  const measure = useCallback((row: HTMLDivElement | null) => {
    const buttons = Array.from(row?.querySelectorAll("button") ?? []);
    setSpans(
      buttons.map(({ offsetLeft, offsetWidth }) => ({
        start: offsetLeft,
        end: offsetLeft + offsetWidth,
      })),
    );
  }, []);

  const pick = (reaction: Reaction) => {
    if (message) stores.chat.react(message, reaction);
    clearTimeout(closing.current);
    if (Device.prefersReducedMotion) onDone();
    else closing.current = setTimeout(onDone, CLOSE_AFTER_MS);
  };

  return (
    <div ref={measure} className="relative isolate flex justify-between">
      <StretchHighlight
        target={spans[chosen] ?? null}
        axis="x"
        radius={24}
        className="bg-lamp"
      />
      {CHOICES.map(([reaction, emoji], index) => (
        <motion.button
          key={reaction}
          type="button"
          aria-label={reaction.replace("_", " ")}
          aria-pressed={index === chosen}
          whileTap="pressed"
          onClick={() => pick(reaction)}
          className="flex size-12 cursor-pointer items-center justify-center rounded-full bg-raised text-[28px]"
        >
          <motion.span
            initial={{ scale: 0.4, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ ...SPRING.pop, delay: index * 0.03 }}
            // Above the highlight, which itself covers the button's own circle.
            className="relative z-10"
          >
            <PressPop>{emoji}</PressPop>
          </motion.span>
        </motion.button>
      ))}
    </div>
  );
}
