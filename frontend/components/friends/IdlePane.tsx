"use client";

import { FriendWindow } from "@/components/ui/FriendWindow";
import { useStore } from "@/hooks/useStore";
import { stores } from "@/stores";
import { FriendsStore } from "@/stores/friends.store";

const MOST_WINDOWS = 12;

/** Fills the chat side of a wide screen while no chat is open. */
export function IdlePane() {
  const { user } = useStore(stores.session);
  const { list, loaded } = useStore(stores.friends);
  const { online } = useStore(stores.lobby);
  const friends = list.filter(({ status }) => status === "ACCEPTED");
  const present = friends.filter(({ id }) => online.has(id));

  const message = () => {
    if (!friends.length) {
      return {
        title: "No friends yet",
        text: user?.is_guest
          ? "Type someone's code to ask them to chat. Your chats open here."
          : "Share your code or add someone else's. Your chats open here.",
      };
    }
    if (!present.length) {
      return {
        title: "Nobody is online",
        text: friends.some(({ reachable }) => reachable)
          ? "You can still ask a friend who turned on notifications."
          : "A friend's window lights up when they come online.",
      };
    }
    return {
      title:
        present.length === 1
          ? `${FriendsStore.nameOf(present[0])} is online`
          : `${present.length} friends are online`,
      text: "Ask to chat. It opens here when they say yes.",
    };
  };

  if (!loaded) return <div className="flex-1" />;

  const { title, text } = message();
  return (
    <main className="flex min-w-0 flex-1 flex-col items-center justify-center gap-8 px-8">
      <div aria-hidden className="flex max-w-md flex-wrap justify-center gap-6">
        {friends.slice(0, MOST_WINDOWS).map(({ id }) => (
          <FriendWindow key={id} seed={id} lit={online.has(id)} size={64} />
        ))}
        {!friends.length && <FriendWindow seed={1} lit={false} size={64} />}
      </div>
      <div className="max-w-sm text-center">
        <h2 className="text-[22px] font-semibold leading-7 text-ink">{title}</h2>
        <p className="mt-1 text-[15px] leading-[22px] text-soft">{text}</p>
      </div>
    </main>
  );
}
