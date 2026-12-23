"use client";

import { Form } from "@/components/ui/Form";
import { Sheet } from "@/components/ui/Sheet";
import { RULES } from "@/lib/validation";
import { stores } from "@/stores";
import { FriendsStore } from "@/stores/friends.store";

interface AddFriendSheetProps {
  open: boolean;
  onClose: () => void;
}

const FIELDS = {
  friend_code: {
    label: "Their code",
    required: "Enter your friend's code.",
    rules: [RULES.friendCode],
    placeholder: "X9K-2M4",
    autoComplete: "off",
    maxLength: 9,
    format: (value: string) => value.toUpperCase(),
  },
};

export function AddFriendSheet({ open, onClose }: AddFriendSheetProps) {
  const submit = async ({ friend_code }: Record<"friend_code", string>) => {
    const friend = await stores.friends.add(friend_code);
    const name = FriendsStore.nameOf(friend);
    onClose();
    stores.toast.show(
      friend.status === "ACCEPTED" ? `You and ${name} are friends now` : `Asked ${name}`,
    );
  };

  return (
    <Sheet open={open} title="Add a friend" onClose={onClose}>
      <Form fields={FIELDS} submitLabel="Send request" onSubmit={submit} />
    </Sheet>
  );
}
