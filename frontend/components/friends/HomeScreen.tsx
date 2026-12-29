"use client";

import { useState } from "react";

import { Button } from "@/components/ui/Button";
import { ElasticScroll } from "@/components/ui/ElasticScroll";
import { Icon } from "@/components/ui/Icon";
import { IconButton } from "@/components/ui/IconButton";
import { ListGroup } from "@/components/ui/ListGroup";
import { StatusLabel } from "@/components/ui/StatusLabel";
import { useIsWide } from "@/hooks/useIsWide";
import { useLeaveWarning } from "@/hooks/useLeaveWarning";
import { useStore } from "@/hooks/useStore";
import type { Friend } from "@/services/friend.service";
import { stores } from "@/stores";

import { AccountSheet } from "./AccountSheet";
import { AddFriendSheet } from "./AddFriendSheet";
import { FriendRow } from "./FriendRow";
import { FriendSheet } from "./FriendSheet";
import { GetCodeCard } from "./GetCodeCard";
import { InviteSheet } from "./InviteSheet";
import { NotificationsSheet } from "./NotificationsSheet";
import { NotificationSwitch } from "./NotificationSwitch";
import { OwnCode } from "./OwnCode";

type OpenSheet = "add" | "account" | "notifications" | null;

export function HomeScreen() {
  const { user } = useStore(stores.session);
  const { list, loaded } = useStore(stores.friends);
  const { online, connected, roomElsewhere } = useStore(stores.lobby);
  const { room, ending } = useStore(stores.chat);
  const isWide = useIsWide();
  const [sheet, setSheet] = useState<OpenSheet>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);

  const isGuest = !!user?.is_guest;
  // Whoever is asking at this moment already has the screen.
  const newCount = stores.friends.newlyAsking.filter(({ id }) => id !== stores.lobby.incoming?.friend).length;
  const addLabel = isGuest ? "Got another code?" : "Add a friend";
  const accepted = list.filter(({ status }) => status === "ACCEPTED");
  useLeaveWarning(isGuest && accepted.length > 0);
  // A locked phone drops off, but the person you are chatting with has not gone.
  const isAround = ({ id }: Friend) => online.has(id) || (!ending && room?.friend === id);
  const waiting = list.filter(({ status }) => status === "PENDING");
  const groups = [
    {
      title: "Wants to be friends",
      friends: waiting.filter(({ direction }) => direction === "incoming"),
    },
    { title: "Online", friends: accepted.filter(isAround) },
    { title: "Offline", friends: accepted.filter((friend) => !isAround(friend)) },
    {
      title: "Waiting for an answer",
      friends: waiting.filter(({ direction }) => direction === "outgoing"),
    },
  ].filter(({ friends }) => friends.length);

  return (
    // Beside a chat on a wide screen, the chat is the main content.
    <div
      role={isWide ? "complementary" : "main"}
      aria-label="Friends"
      className="flex h-full flex-col"
    >
      <ElasticScroll className="safe-top mx-auto w-full max-w-lg px-4 pb-8">
        <div className="flex items-start justify-between pb-4 pt-6">
          <div>
            <h1 className="text-[34px] font-semibold leading-[41px] tracking-[-0.01em] text-ink wide:text-[26px] wide:leading-8">
              Friends
            </h1>
            <div aria-live="polite" className="text-[15px] leading-5 text-faint">
              <StatusLabel online={connected}>{!connected && ", connecting"}</StatusLabel>
            </div>
          </div>
          <div className="-mr-2 flex">
            <div className="relative">
              <IconButton
                icon="bell"
                label={newCount ? `Notifications, ${newCount} new` : "Notifications"}
                onPress={() => setSheet("notifications")}
                className="text-ink"
              />
              {newCount > 0 && (
                <span
                  aria-hidden
                  className="pointer-events-none absolute right-0.5 top-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-lamp px-1 text-[13px] font-semibold leading-none tabular-nums text-on-lamp"
                >
                  {newCount}
                </span>
              )}
            </div>
            <IconButton
              icon="person"
              label="Your account"
              onPress={() => setSheet("account")}
              className="text-ink"
            />
          </div>
        </div>

        <div className="space-y-8">
          {roomElsewhere && (
            <div className="flex items-center justify-between gap-3 rounded-[18px] bg-card py-3 pl-4 pr-3">
              <p className="text-[15px] leading-5 text-soft">
                You&apos;re chatting with {stores.friends.nameById(roomElsewhere.friend)} in another
                window
              </p>
              <Button compact tone="lit" onClick={() => stores.lobby.continueHere()}>
                Move here
              </Button>
            </div>
          )}
          <div className="space-y-3">
            {isGuest ? <GetCodeCard /> : <OwnCode />}
            <NotificationSwitch />
          </div>
          {loaded && !groups.length && <NoFriends isGuest={isGuest} />}
          {groups.map(({ title, friends }) => (
            <div key={title} className="friend-rows">
              <ListGroup title={title} presses="tap">
                {friends.map((friend: Friend) => (
                  <FriendRow key={friend.id} friend={friend} onSelect={() => setSelectedId(friend.id)} />
                ))}
              </ListGroup>
            </div>
          ))}
        </div>
      </ElasticScroll>

      <div className="safe-bottom mx-auto w-full max-w-lg px-4 pt-3">
        <Button tone="primary" wide onClick={() => setSheet("add")}>
          <Icon name="personAdd" size={22} />
          {addLabel}
        </Button>
      </div>

      <AddFriendSheet open={sheet === "add"} title={addLabel} onClose={() => setSheet(null)} />
      <NotificationsSheet open={sheet === "notifications"} onClose={() => setSheet(null)} />
      <AccountSheet open={sheet === "account"} onClose={() => setSheet(null)} />
      <FriendSheet
        friend={list.find(({ id }) => id === selectedId)}
        onClose={() => setSelectedId(null)}
      />
      <InviteSheet />
    </div>
  );
}

function NoFriends({ isGuest }: { isGuest: boolean }) {
  return (
    <p className="px-4 text-[17px] leading-6 text-soft">
      {isGuest
        ? "Type the code of someone you liked talking to."
        : "Send your code to someone you liked talking to, or add theirs."}{" "}
      When they come online, their window lights up here.
    </p>
  );
}
