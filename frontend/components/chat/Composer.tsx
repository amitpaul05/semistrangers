"use client";

import { AnimatePresence, motion } from "motion/react";
import { type FormEvent, type KeyboardEvent, useEffect, useRef, useState } from "react";

import { Icon } from "@/components/ui/Icon";
import { IconButton } from "@/components/ui/IconButton";
import { PressPop } from "@/components/ui/PressPop";
import { useStore } from "@/hooks/useStore";
import { Device } from "@/lib/device";
import { FADE, SPRING } from "@/lib/motion";
import { stores } from "@/stores";
import { ChatStore } from "@/stores/chat.store";

export function Composer({ name }: { name: string }) {
  const { replyTo } = useStore(stores.chat);
  const [text, setText] = useState("");
  const input = useRef<HTMLTextAreaElement>(null);
  const canSend = !!text.trim();

  useEffect(() => {
    if (replyTo || !Device.isTouch) input.current?.focus();
  }, [replyTo]);

  const submit = (event?: FormEvent) => {
    event?.preventDefault();
    if (!canSend) return;
    stores.chat.sendMessage(text);
    setText("");
  };

  const handleChange = (value: string) => {
    setText(value);
    if (value.trim()) stores.chat.typing();
  };

  // On a phone, Enter writes a new line and the button sends.
  const handleKeyDown = (event: KeyboardEvent) => {
    const plainEnter = event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing;
    if (plainEnter && !Device.isTouch) {
      event.preventDefault();
      submit();
    }
  };

  return (
    <div className="safe-bottom shrink-0 border-t border-line bg-card pt-2">
      <div className="mx-auto max-w-3xl px-4">
        <AnimatePresence initial={false}>
          {replyTo && (
            <motion.div
              key={replyTo.id}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={FADE}
              className="mb-2 flex items-center gap-2"
            >
              <div className="min-w-0 flex-1 border-l-2 border-lamp pl-3">
                <p className="text-[13px] font-medium leading-[18px] text-lamp-text">
                  Replying to {replyTo.mine ? "yourself" : name}
                </p>
                <p className="truncate text-[15px] leading-5 text-soft">{replyTo.text}</p>
              </div>
              <IconButton
                icon="close"
                label="Cancel reply"
                onPress={() => stores.chat.replyTo(null)}
                className="-mr-2 text-faint"
              />
            </motion.div>
          )}
        </AnimatePresence>
        <form
          onSubmit={submit}
          className="flex items-end rounded-[22px] bg-raised ring-inset transition-shadow duration-150 focus-within:ring-1 focus-within:ring-faint"
        >
          <textarea
            ref={input}
            rows={1}
            value={text}
            maxLength={ChatStore.MAX_LENGTH}
            onChange={(event) => handleChange(event.target.value)}
            onKeyDown={handleKeyDown}
            aria-label={`Message ${name}`}
            placeholder="Message"
            className="composer-input min-w-0 flex-1 resize-none bg-transparent py-[11px] pl-4 pr-2 text-[17px] leading-[22px] text-ink outline-none placeholder:text-faint pointer-fine:text-[15px]"
          />
          <motion.button
            type="submit"
            aria-label="Send"
            disabled={!canSend}
            // Keeps the text field focused, so the phone's keyboard stays open.
            onPointerDown={(event) => event.preventDefault()}
            initial={false}
            animate={{ scale: canSend ? 1 : 0.6, opacity: canSend ? 1 : 0 }}
            whileTap="pressed"
            transition={SPRING.pop}
            className="flex size-11 shrink-0 cursor-pointer items-center justify-center"
          >
            <span className="flex size-8 items-center justify-center rounded-full bg-lamp text-on-lamp">
              <PressPop>
                <Icon name="send" size={18} />
              </PressPop>
            </span>
          </motion.button>
        </form>
      </div>
    </div>
  );
}
