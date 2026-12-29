"use client";

import { Button } from "@/components/ui/Button";
import { Switch } from "@/components/ui/Switch";
import { useStore } from "@/hooks/useStore";
import { stores } from "@/stores";
import { FriendsStore } from "@/stores/friends.store";
import type { NotificationStatus } from "@/stores/notifications.store";

const EXPLANATIONS: Record<NotificationStatus, string> = {
  unknown: "Get notified when a friend wants to chat.",
  off: "Get notified when a friend wants to chat.",
  on: "Friends can ask you to chat while you're away.",
  blocked: "Your browser blocks them. Allow notifications in its settings for this site.",
  install: "On iPhone, tap Share, then Add to Home Screen. Open it from there to turn this on.",
  unsupported: "This browser can't show notifications. Try Chrome.",
};

export function NotificationSwitch() {
  const { status, busy } = useStore(stores.notifications);
  useStore(stores.friends);
  const { invites } = useStore(stores.lobby);
  const asked = invites.find(({ direction }) => direction === "outgoing");
  const friend = asked && stores.friends.find(asked.friend);
  const name = friend ? FriendsStore.nameOf(friend) : stores.friends.firstName;
  const on = status === "on";
  // People allow this more easily when they know who it is for.
  const suggesting = status === "off" && !!name;
  // A browser that never did this before can need half a minute.
  const turningOn = busy && !on;
  const explanation = () => {
    if (turningOn) return "Turning on. The first time can take a minute.";
    if (suggesting) return "Even when this page is closed.";
    return EXPLANATIONS[status];
  };

  return (
    <section className="flex items-center justify-between gap-4 rounded-[18px] bg-card py-3 pl-4 pr-3">
      <div className="min-w-0">
        <h2 id="notifications" className="text-[17px] font-medium leading-[22px] text-ink">
          {suggesting
            ? `Get notified when ${name} ${friend ? "answers" : "wants to chat"}`
            : "Notifications when you're away"}
        </h2>
        <p
          id="notifications-help"
          aria-live="polite"
          className="mt-0.5 text-[15px] leading-5 text-faint"
        >
          {explanation()}
        </p>
      </div>
      {suggesting ? (
        <Button compact tone="lit" disabled={busy} onClick={() => stores.notifications.turnOn()}>
          Turn on
        </Button>
      ) : (
        <Switch
          on={on}
          busy={busy}
          disabled={!on && status !== "off"}
          labelledBy="notifications"
          describedBy="notifications-help"
          onChange={() => (on ? stores.notifications.turnOff() : stores.notifications.turnOn())}
        />
      )}
    </section>
  );
}
