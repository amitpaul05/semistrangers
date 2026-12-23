"use client";

import { useState } from "react";

import { Button } from "@/components/ui/Button";
import { Sheet } from "@/components/ui/Sheet";
import { useBackGuard } from "@/hooks/useBackGuard";
import { useStore } from "@/hooks/useStore";
import { stores } from "@/stores";
import type { Message } from "@/stores/chat.store";
import type { OpenRoom } from "@/stores/lobby.store";

import { ChatHeader } from "./ChatHeader";
import { Composer } from "./Composer";
import { EndedNotice } from "./EndedNotice";
import { MessageActions } from "./MessageActions";
import { MessageList } from "./MessageList";

export function ChatScreen({ room }: { room: OpenRoom }) {
  const { ending } = useStore(stores.chat);
  useStore(stores.friends);
  const [leaving, setLeaving] = useState(false);
  const [selected, setSelected] = useState<Message | null>(null);
  const name = stores.friends.nameById(room.friend);

  const leave = () => {
    if (ending) stores.chat.close();
    else setLeaving(true);
  };
  useBackGuard(leave);

  return (
    <main className="flex h-full flex-col bg-page">
      <ChatHeader friend={room.friend} name={name} onLeave={leave} />
      <MessageList name={name} onSelect={setSelected} />
      {ending ? <EndedNotice ending={ending} name={name} /> : <Composer name={name} />}

      <MessageActions message={selected} onClose={() => setSelected(null)} />
      <Sheet open={leaving && !ending} title="End this chat?" onClose={() => setLeaving(false)}>
        <p className="text-[17px] leading-6 text-soft">
          Every message disappears for both of you. {name} stays in your friends.
        </p>
        <div className="space-y-2 pt-6">
          <Button tone="danger" wide onClick={() => stores.chat.end()}>
            End chat
          </Button>
          <Button tone="plain" wide onClick={() => setLeaving(false)}>
            Keep talking
          </Button>
        </div>
      </Sheet>
    </main>
  );
}
