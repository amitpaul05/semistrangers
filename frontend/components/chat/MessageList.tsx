"use client";

import { AnimatePresence, motion } from "motion/react";

import { ElasticScroll } from "@/components/ui/ElasticScroll";
import { useStore } from "@/hooks/useStore";
import { SPRING } from "@/lib/motion";
import { stores } from "@/stores";
import type { Message } from "@/stores/chat.store";

import { MessageBubble } from "./MessageBubble";
import { MessageStatus } from "./MessageStatus";
import { PartnerNote } from "./PartnerNote";

interface MessageListProps {
  name: string;
  onSelect: (message: Message) => void;
}

const GROUP_WITHIN_MS = 60_000;

const belongTogether = (first: Message | undefined, second: Message | undefined): boolean =>
  !!first &&
  !!second &&
  first.mine === second.mine &&
  second.sent_at - first.sent_at < GROUP_WITHIN_MS;

export function MessageList({ name, onSelect }: MessageListProps) {
  const { room, messages, ready, partnerAway, partnerTyping, ending } = useStore(stores.chat);
  const lastMine = messages.findLast(({ mine }) => mine);

  return (
    <ElasticScroll
      followEnd
      jumpKey={lastMine?.id}
      className="mx-auto flex max-w-3xl flex-col justify-end px-4 pb-3 pt-6"
    >
      {ready && (
        <>
          <p className="mx-auto max-w-72 pb-6 text-center text-[13px] leading-[18px] text-faint">
            Only the two of you can see this. It disappears when either of you ends it.
          </p>
          <ol aria-live="polite" aria-relevant="additions" className="flex flex-col">
            <AnimatePresence initial={false}>
              {messages.map((message, index) => (
                <MessageBubble
                  key={message.id}
                  message={message}
                  quoted={messages.find(({ id }) => id === message.reply_to)}
                  name={name}
                  joinsPrevious={belongTogether(messages[index - 1], message)}
                  joinsNext={belongTogether(message, messages[index + 1])}
                  locked={!!ending}
                  onSelect={onSelect}
                />
              ))}
            </AnimatePresence>
          </ol>
          {lastMine && !ending && <MessageStatus message={lastMine} />}
          {partnerAway && !ending && <PartnerNote name={name} notified={room?.notified} />}
          <AnimatePresence>{partnerTyping && <TypingBubble key="typing" />}</AnimatePresence>
        </>
      )}
    </ElasticScroll>
  );
}

function TypingBubble() {
  return (
    <motion.div
      aria-hidden
      initial={{ opacity: 0, scale: 0.6 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.6 }}
      transition={SPRING.pop}
      className="mt-2 flex h-[38px] w-fit origin-bottom-left items-center gap-1 rounded-[19px] bg-raised px-3.5"
    >
      {[0, 160, 320].map((delay) => (
        <span
          key={delay}
          style={{ animationDelay: `${delay}ms` }}
          className="typing-dot size-2 rounded-full bg-soft"
        />
      ))}
    </motion.div>
  );
}
