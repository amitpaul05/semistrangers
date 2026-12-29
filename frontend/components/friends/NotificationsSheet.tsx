"use client";

import { useEffect } from "react";

import { Button } from "@/components/ui/Button";
import { FriendWindow } from "@/components/ui/FriendWindow";
import { IconButton } from "@/components/ui/IconButton";
import { ListGroup } from "@/components/ui/ListGroup";
import { Sheet } from "@/components/ui/Sheet";
import { useNow } from "@/hooks/useNow";
import { useStore } from "@/hooks/useStore";
import { LastOnline } from "@/lib/last-online";
import type { Friend } from "@/services/friend.service";
import { stores } from "@/stores";
import { FriendsStore } from "@/stores/friends.store";

interface NotificationsSheetProps {
  open: boolean;
  onClose: () => void;
}

export function NotificationsSheet({ open, onClose }: NotificationsSheetProps) {
  useStore(stores.friends);
  const { asking, newlyAsking } = stores.friends;
  const unseen = open && newlyAsking.length > 0;

  useEffect(() => {
    if (unseen) void stores.toast.guard(() => stores.friends.markAsked());
  }, [unseen]);

  return (
    <Sheet open={open} title="Notifications" onClose={onClose}>
      {asking.length ? (
        <div className="raised-rows">
          <ListGroup>
            {asking.map((friend) => (
              <ChatRequestRow key={friend.id} friend={friend} onDone={onClose} />
            ))}
          </ListGroup>
        </div>
      ) : (
        <p className="pb-4 text-[17px] leading-6 text-soft">
          Nothing new. When someone asks to chat while you&apos;re away, you&apos;ll see it here.
        </p>
      )}
    </Sheet>
  );
}

function ChatRequestRow({ friend, onDone }: { friend: Friend; onDone: () => void }) {
  const { online } = useStore(stores.lobby);
  const { room, ending } = useStore(stores.chat);
  const now = useNow();
  const isOnline = online.has(friend.id);
  const name = FriendsStore.nameOf(friend);

  const chat = () => {
    onDone();
    stores.lobby.invite(friend.id);
  };

  return (
    <li className="flex min-h-[68px] items-center gap-3 py-2 pl-4 pr-1">
      <FriendWindow seed={friend.id} lit={isOnline} />
      <div className="min-w-0 flex-1">
        <p className="truncate text-[17px] font-medium leading-[22px] text-ink">{name}</p>
        <p className="text-[15px] leading-5 text-faint">
          Asked {friend.asked_me_at && LastOnline.ago(friend.asked_me_at, now)}
        </p>
      </div>
      {friend.status === "PENDING" ? (
        <Button
          compact
          tone="primary"
          onClick={() => stores.toast.guard(() => stores.friends.accept(friend.id))}
        >
          Accept
        </Button>
      ) : (
        (!room || ending) && (
          <Button compact tone="lit" onClick={chat}>
            {isOnline ? "Open chat" : "Ask to chat"}
          </Button>
        )
      )}
      <IconButton
        icon="close"
        label={`Dismiss ${name}`}
        className="text-faint"
        onPress={() => stores.toast.guard(() => stores.friends.dismissChatRequest(friend.id))}
      />
    </li>
  );
}
