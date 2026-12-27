"use client";

import { useEffect } from "react";

import { Button } from "@/components/ui/Button";
import { Countdown } from "@/components/ui/Countdown";
import { FriendWindow } from "@/components/ui/FriendWindow";
import { Sheet } from "@/components/ui/Sheet";
import { useStore } from "@/hooks/useStore";
import { Device } from "@/lib/device";
import { stores } from "@/stores";

export function InviteSheet() {
  useStore(stores.lobby);
  useStore(stores.friends);
  const invite = stores.lobby.incoming;
  const friend = invite?.friend ?? null;
  const name = stores.friends.nameById(friend);
  const isRequest = stores.friends.find(friend)?.status === "PENDING";

  useEffect(() => {
    if (friend === null) return;
    const title = document.title;
    document.title = `${name} wants to chat`;
    Device.tick();
    return () => {
      document.title = title;
    };
  }, [friend, name]);

  const decline = () => {
    if (friend !== null) stores.lobby.decline(friend);
  };

  return (
    <Sheet open={!!invite} title={`${name} wants to chat`} onClose={decline}>
      {invite && (
        <>
          <div className="flex justify-center pb-6 pt-2">
            <FriendWindow seed={invite.friend} lit size={88} />
          </div>
          <Countdown invite={invite} />
          <div className="space-y-2 pt-6">
            <Button tone="lit" wide onClick={() => stores.lobby.accept(invite.friend)}>
              {isRequest ? "Accept and chat" : "Open the chat"}
            </Button>
            <Button tone="plain" wide onClick={decline}>
              Not now
            </Button>
          </div>
        </>
      )}
    </Sheet>
  );
}
