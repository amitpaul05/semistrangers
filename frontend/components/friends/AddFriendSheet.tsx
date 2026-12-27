"use client";

import { Form } from "@/components/ui/Form";
import { Sheet } from "@/components/ui/Sheet";
import { RULES } from "@/lib/validation";
import { stores } from "@/stores";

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
    await stores.addFriend(friend_code);
    onClose();
  };

  return (
    <Sheet open={open} title="Add a friend" onClose={onClose}>
      <Form fields={FIELDS} submitLabel="Ask to chat" onSubmit={submit} />
    </Sheet>
  );
}
