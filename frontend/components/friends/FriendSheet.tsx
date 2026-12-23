"use client";

import { useState } from "react";

import { ActionRow } from "@/components/ui/ActionRow";
import { Button } from "@/components/ui/Button";
import { Form } from "@/components/ui/Form";
import { ListGroup } from "@/components/ui/ListGroup";
import { Sheet } from "@/components/ui/Sheet";
import type { Friend } from "@/services/friend.service";
import { stores } from "@/stores";
import { FriendsStore } from "@/stores/friends.store";

interface FriendSheetProps {
  friend: Friend | undefined;
  onClose: () => void;
}

export function FriendSheet({ friend, onClose }: FriendSheetProps) {
  return (
    <Sheet open={!!friend} title={FriendsStore.nameOf(friend)} onClose={onClose}>
      {friend && <FriendOptions key={friend.id} friend={friend} onDone={onClose} />}
    </Sheet>
  );
}

const REMOVE_LABELS = { incoming: "Decline request", outgoing: "Cancel request" };

function FriendOptions({ friend, onDone }: { friend: Friend; onDone: () => void }) {
  const [confirming, setConfirming] = useState<"remove" | "block" | null>(null);
  const isFriend = friend.status === "ACCEPTED";
  const name = FriendsStore.nameOf(friend);

  const run = async (action: () => Promise<void>) => {
    if (!(await stores.toast.guard(action))) return;
    if (stores.chat.state.room?.friend === friend.id) stores.chat.close();
    onDone();
  };
  const actions = {
    remove: {
      label: isFriend ? "Remove friend" : REMOVE_LABELS[friend.direction],
      warning: `${name} disappears from your list, and you from theirs.`,
      perform: () => stores.friends.remove(friend.id),
    },
    block: {
      label: "Block",
      warning: `${name} can't reach you any more. They won't be told.`,
      perform: () => stores.friends.block(friend.id),
    },
  };

  if (confirming) {
    const { label, warning, perform } = actions[confirming];
    return (
      <>
        <p className="text-[17px] leading-6 text-soft">{warning}</p>
        <div className="space-y-2 pt-6">
          <Button tone="danger" wide onClick={() => run(perform)}>
            {label}
          </Button>
          <Button tone="plain" wide onClick={() => setConfirming(null)}>
            Keep
          </Button>
        </div>
      </>
    );
  }

  return (
    <div className="space-y-8">
      {isFriend && (
        <Form
          fields={{
            nickname: {
              label: "Your nickname for them",
              hint: "Only you see this.",
              placeholder: friend.display_name,
              autoCapitalize: "words",
              autoComplete: "off",
              maxLength: 30,
            },
          }}
          initial={{ nickname: friend.nickname }}
          submitLabel="Save"
          onSubmit={async ({ nickname }) => {
            await stores.friends.rename(friend.id, nickname.trim());
            onDone();
          }}
        />
      )}
      <div className="raised-rows">
        <ListGroup presses="slide">
          <ActionRow
            icon="remove"
            label={actions.remove.label}
            danger
            onPress={() => setConfirming("remove")}
          />
          <ActionRow
            icon="block"
            label={actions.block.label}
            danger
            onPress={() => setConfirming("block")}
          />
        </ListGroup>
      </div>
    </div>
  );
}
