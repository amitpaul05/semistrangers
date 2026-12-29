"use client";

import { motion } from "motion/react";

import { Button } from "@/components/ui/Button";
import { Countdown } from "@/components/ui/Countdown";
import { FriendWindow } from "@/components/ui/FriendWindow";
import { StatusLabel } from "@/components/ui/StatusLabel";
import { useNow } from "@/hooks/useNow";
import { useStore } from "@/hooks/useStore";
import { LastOnline } from "@/lib/last-online";
import { SPRING } from "@/lib/motion";
import type { Friend } from "@/services/friend.service";
import { stores } from "@/stores";
import { FriendsStore } from "@/stores/friends.store";

const ANSWER_LABELS = { declined: "Not right now", unanswered: "No answer" };

interface FriendRowProps {
  friend: Friend;
  onSelect: () => void;
}

export function FriendRow({ friend, onSelect }: FriendRowProps) {
  const { online, invites } = useStore(stores.lobby);
  const now = useNow();
  const { room, partnerAway, ending } = useStore(stores.chat);
  const chatting = !!room && !ending;
  const isPartner = chatting && room.friend === friend.id;
  const invite = invites.find((candidate) => candidate.friend === friend.id);
  const answer = stores.lobby.answerFrom(friend.id);
  const asking = invite?.direction === "outgoing";
  const reconnecting = isPartner && partnerAway;
  const isOnline = online.has(friend.id) && !reconnecting;
  const isPending = friend.status === "PENDING";
  const isRequest = isPending && friend.direction === "incoming";
  const isWaiting = !!friend.asked_at && !invite && !isPartner;
  // Asking again would change nothing before they come back.
  const canTakeBack = isWaiting && !isPending && !isOnline && !friend.reachable;
  const answered = answer && ` · ${ANSWER_LABELS[answer.reason]}`;
  const detail = () => {
    // Whether they are online stays private until they accept.
    if (asking && isPending) return "Waiting for them to accept";
    if (asking) return isOnline ? "Asking" : "Notification sent";
    // Two friends can share a name, so the code helps to tell a request apart.
    if (isPending) return [friend.friend_code, answered];
    return (
      <StatusLabel
        online={isOnline}
        reconnecting={reconnecting && !room.notified}
        away={reconnecting ? "Waiting for them" : LastOnline.describe(friend.last_online, now)}
      >
        {friend.nickname && ` · ${friend.display_name}`}
        {answered}
      </StatusLabel>
    );
  };

  return (
    <motion.li
      layout="position"
      transition={SPRING.screen}
      aria-current={isPartner || undefined}
      className={`flex min-h-[68px] items-center gap-3 pr-3 transition-colors duration-150 ${
        isPartner ? "wide:bg-raised" : ""
      }`}
    >
      <button
        type="button"
        onClick={onSelect}
        className="flex min-w-0 flex-1 cursor-pointer items-center gap-3 py-2 pl-4 text-left"
      >
        <FriendWindow seed={friend.id} lit={isOnline} />
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[17px] font-medium leading-[22px] text-ink">
            {FriendsStore.nameOf(friend)}
          </span>
          <span className="block text-[15px] leading-5 text-faint">{detail()}</span>
          {isWaiting && (
            <span className="block text-[15px] leading-5 text-faint">They&apos;ll see you asked</span>
          )}
          {asking && (
            <span className="mt-1.5 block max-w-32">
              <Countdown invite={invite} />
            </span>
          )}
        </span>
      </button>
      {isRequest && (
        <Button
          compact
          tone="primary"
          onClick={() => stores.toast.guard(() => stores.friends.accept(friend.id))}
        >
          Accept
        </Button>
      )}
      {(asking || canTakeBack) && (
        <Button compact onClick={() => stores.lobby.cancel(friend.id)}>
          Cancel
        </Button>
      )}
      {isPending && !isRequest && !invite && !chatting && (
        <Button compact onClick={() => stores.lobby.invite(friend.id)}>
          Ask again
        </Button>
      )}
      {!isPending && !canTakeBack && !invite && !chatting && (
        <Button compact tone={isOnline ? "lit" : "quiet"} onClick={() => stores.lobby.invite(friend.id)}>
          Ask to chat
        </Button>
      )}
    </motion.li>
  );
}
