"use client";

import { Button } from "@/components/ui/Button";
import { Sheet } from "@/components/ui/Sheet";
import { useStore } from "@/hooks/useStore";
import { stores } from "@/stores";

import { EntryForm } from "./EntryForm";

export function SaveAccountSheet() {
  const { user, saving } = useStore(stores.session);
  useStore(stores.friends);
  const friend = stores.friends.firstName;
  const close = () => stores.session.stopSaving();

  return (
    <Sheet
      open={saving && !!user?.is_guest}
      title={friend ? `Don't lose ${friend}` : "Save your account"}
      onClose={close}
    >
      <p className="pb-5 text-[17px] leading-6 text-soft">
        Choose a username and password, so you can come back from any phone or browser. You also get
        a code of your own.
      </p>
      {user && <EntryForm way="save" initial={{ display_name: user.display_name }} />}
      <Button tone="plain" wide onClick={close}>
        Later
      </Button>
    </Sheet>
  );
}
