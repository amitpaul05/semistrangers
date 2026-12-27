"use client";

import { Sheet } from "@/components/ui/Sheet";
import { stores } from "@/stores";

import { CodeForm } from "./CodeForm";

interface AddFriendSheetProps {
  open: boolean;
  title: string;
  onClose: () => void;
}

export function AddFriendSheet({ open, title, onClose }: AddFriendSheetProps) {
  const submit = async (friendCode: string) => {
    await stores.addFriend(friendCode);
    onClose();
  };

  return (
    <Sheet open={open} title={title} onClose={onClose}>
      <CodeForm onSubmit={submit} />
    </Sheet>
  );
}
