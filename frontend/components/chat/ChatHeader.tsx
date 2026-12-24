"use client";

import { AnimatePresence, motion } from "motion/react";

import { Button } from "@/components/ui/Button";
import { FriendWindow } from "@/components/ui/FriendWindow";
import { StatusLabel } from "@/components/ui/StatusLabel";
import { useStore } from "@/hooks/useStore";
import { FADE } from "@/lib/motion";
import { stores } from "@/stores";

interface ChatHeaderProps {
  friend: number;
  name: string;
  onLeave: () => void;
}

export function ChatHeader({ friend, name, onLeave }: ChatHeaderProps) {
  const { room, connected, partnerAway, partnerTyping, ending } = useStore(stores.chat);
  const { online } = useStore(stores.lobby);
  const here = !!room && !ending && !partnerAway && online.has(friend);

  const status = () => {
    if (!room) return "";
    if (ending) return "ended";
    if (!connected) return "connecting";
    if (partnerAway) return room.notified ? "waiting" : "reconnecting";
    if (partnerTyping) return "typing";
    return online.has(friend) ? "online" : "away";
  };
  const labels = {
    "": null,
    ended: "Chat ended",
    connecting: "Connecting",
    reconnecting: <StatusLabel online={false} reconnecting />,
    waiting: <StatusLabel online={false} away="Waiting for them" />,
    typing: "Typing",
    online: <StatusLabel online />,
    away: <StatusLabel online={false} away="Away" />,
  };

  return (
    <header className="safe-top shrink-0 border-b border-line bg-card">
      <div className="mx-auto flex h-[60px] max-w-3xl items-center gap-3 px-4 wide:max-w-none wide:px-6">
        <FriendWindow seed={friend} lit={here} size={34} />
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-[17px] font-semibold leading-[22px] text-ink">{name}</h1>
          <div aria-live="polite" className="relative h-[18px] text-[13px] leading-[18px] text-faint">
            <AnimatePresence initial={false}>
              <motion.p
                key={status()}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={FADE}
                className="absolute inset-0 truncate"
              >
                {labels[status()]}
              </motion.p>
            </AnimatePresence>
          </div>
        </div>
        <Button compact tone={ending ? "quiet" : "danger"} onClick={onLeave}>
          {ending ? "Close" : "End"}
        </Button>
      </div>
    </header>
  );
}
