"use client";

import { motion, type PanInfo, useMotionValue, useTransform } from "motion/react";
import { memo } from "react";

import { Icon, type IconName } from "@/components/ui/Icon";
import { PressPop } from "@/components/ui/PressPop";
import { useLongPress } from "@/hooks/useLongPress";
import { Device } from "@/lib/device";
import { SPRING } from "@/lib/motion";
import { stores } from "@/stores";
import { type Message, REACTIONS } from "@/stores/chat.store";

const REPLY_DISTANCE = 48;

interface MessageBubbleProps {
  message: Message;
  quoted: Message | undefined;
  name: string;
  joinsPrevious: boolean;
  joinsNext: boolean;
  locked: boolean;
  onSelect: (message: Message) => void;
}

export const MessageBubble = memo(function MessageBubble({
  message,
  quoted,
  name,
  joinsPrevious,
  joinsNext,
  locked,
  onSelect,
}: MessageBubbleProps) {
  const { mine, text, my_reaction, their_reaction, status } = message;
  const x = useMotionValue(0);
  const hintOpacity = useTransform(x, [12, REPLY_DISTANCE], [0, 1]);
  const hintScale = useTransform(x, [12, REPLY_DISTANCE], [0.5, 1]);

  const select = () => {
    if (locked) return;
    Device.tick();
    onSelect(message);
  };
  const longPress = useLongPress(select);

  const handleDragEnd = (_event: unknown, { offset }: PanInfo) => {
    if (offset.x < REPLY_DISTANCE * 1.6) return;
    Device.tick();
    stores.chat.replyTo(message);
  };

  const reactions = [...new Set([my_reaction, their_reaction])].filter((name) => name !== "");
  const corners = mine
    ? `${joinsPrevious ? "rounded-tr-[6px]" : ""} ${joinsNext ? "rounded-br-[6px]" : ""}`
    : `${joinsPrevious ? "rounded-tl-[6px]" : ""} ${joinsNext ? "rounded-bl-[6px]" : ""}`;

  return (
    <motion.li
      initial={{ opacity: 0, scale: 0.8 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={SPRING.pop}
      className={`relative flex flex-col ${joinsPrevious ? "mt-0.5" : "mt-3"} ${
        reactions.length ? "mb-3.5" : ""
      } ${mine ? "origin-bottom-right items-end" : "origin-bottom-left items-start"}`}
    >
      <motion.span
        aria-hidden
        style={{ opacity: hintOpacity, scale: hintScale }}
        className="absolute left-0 top-1/2 -mt-3 text-soft"
      >
        <Icon name="reply" />
      </motion.span>
      <div
        className={`group flex w-full items-center gap-1 ${mine ? "flex-row-reverse" : ""}`}
      >
        <motion.div
          {...longPress}
          role="button"
          tabIndex={0}
          aria-label={`${mine ? "You" : name}: ${text}. Open options`}
          onKeyDown={(event) => {
            if (event.key === "Enter") select();
          }}
          // With a mouse, dragging selects text; the buttons beside the bubble reply instead.
          drag={locked || !Device.isTouch ? false : "x"}
          dragDirectionLock
          dragConstraints={{ left: 0, right: 0 }}
          dragElastic={{ left: 0, right: 0.55 }}
          dragTransition={{ bounceStiffness: 500, bounceDamping: 32 }}
          onDragEnd={handleDragEnd}
          style={{ x }}
          className={`relative max-w-[78%] select-none rounded-[19px] px-3.5 py-2 text-[17px] leading-[22px] transition-opacity duration-200 pointer-fine:select-text pointer-fine:text-[15px] pointer-fine:leading-5 wide:max-w-[min(78%,520px)] ${corners} ${
            mine ? "bg-lamp text-on-lamp" : "bg-raised text-ink"
          } ${status === "pending" ? "opacity-60" : ""}`}
        >
          {message.reply_to && (
            <p className="mb-1.5 line-clamp-2 border-l-2 border-current pl-2 text-[15px] leading-5 opacity-75 pointer-fine:text-[13px] pointer-fine:leading-[18px]">
              {quoted?.text ?? "An earlier message"}
            </p>
          )}
          <p className="whitespace-pre-wrap break-words [overflow-wrap:anywhere]">{text}</p>
          {reactions.length > 0 && (
            <motion.span
              key={reactions.join()}
              initial={{ scale: 0.3 }}
              animate={{ scale: 1 }}
              transition={SPRING.pop}
              className={`absolute -bottom-3.5 flex h-6 items-center gap-0.5 rounded-full border-2 border-page bg-card px-1.5 text-[13px] ${
                mine ? "left-2" : "right-2"
              }`}
            >
              {reactions.map((reaction) => (
                <span key={reaction}>{REACTIONS[reaction]}</span>
              ))}
            </motion.span>
          )}
        </motion.div>
        {!locked && (
          <div className="hidden shrink-0 opacity-0 transition-opacity duration-150 focus-within:opacity-100 group-hover:opacity-100 pointer-fine:flex">
            <HoverButton icon="reply" label="Reply" onPress={() => stores.chat.replyTo(message)} />
            <HoverButton icon="more" label="More options" onPress={select} />
          </div>
        )}
      </div>
    </motion.li>
  );
});

interface HoverButtonProps {
  icon: IconName;
  label: string;
  onPress: () => void;
}

function HoverButton({ icon, label, onPress }: HoverButtonProps) {
  return (
    <motion.button
      type="button"
      aria-label={label}
      title={label}
      onClick={onPress}
      whileTap="pressed"
      className="flex size-8 cursor-pointer items-center justify-center rounded-full text-faint transition-colors duration-150 hover:bg-raised hover:text-ink"
    >
      <PressPop>
        <Icon name={icon} size={18} />
      </PressPop>
    </motion.button>
  );
}
