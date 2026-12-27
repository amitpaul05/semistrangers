"use client";

import { useState } from "react";

import { ActionRow } from "@/components/ui/ActionRow";
import { Button } from "@/components/ui/Button";
import { ListGroup } from "@/components/ui/ListGroup";
import { Sheet } from "@/components/ui/Sheet";
import { useStore } from "@/hooks/useStore";
import { stores } from "@/stores";

interface AccountSheetProps {
  open: boolean;
  onClose: () => void;
}

export function AccountSheet({ open, onClose }: AccountSheetProps) {
  const { user } = useStore(stores.session);
  const { blocked } = useStore(stores.friends);

  const [leaving, setLeaving] = useState(false);

  const close = () => {
    setLeaving(false);
    onClose();
  };
  const save = () => {
    close();
    stores.session.startSaving();
  };

  const logOut = () => stores.toast.guard(() => stores.session.logOut());

  if (leaving) {
    return (
      <Sheet open={open} title="Log out for good?" onClose={close}>
        <p className="text-[17px] leading-6 text-soft">
          You haven&apos;t saved this account, so logging out deletes it. You lose your friends here,
          and we can&apos;t bring them back.
        </p>
        <div className="space-y-2 pt-6">
          <Button tone="primary" wide onClick={save}>
            Save your account
          </Button>
          <Button tone="danger" wide onClick={logOut}>
            Log out and delete it
          </Button>
        </div>
      </Sheet>
    );
  }

  return (
    <Sheet open={open} title={user?.display_name ?? ""} onClose={close}>
      <div className="raised-rows space-y-8">
        {user?.is_guest ? (
          <ListGroup footer="Until then, it only works in this browser." presses="slide">
            <ActionRow icon="chevronRight" label="Save your account" onPress={save} />
          </ListGroup>
        ) : (
          <ListGroup footer="Friends see your name, never your username.">
            <li className="flex min-h-[50px] items-center justify-between gap-3 px-4 text-[17px]">
              <span className="text-ink">Username</span>
              <span className="truncate text-faint">{user?.username}</span>
            </li>
          </ListGroup>
        )}
        {blocked.length > 0 && (
          <ListGroup title="Blocked">
            {blocked.map((person) => (
              <li
                key={person.id}
                className="flex min-h-[56px] items-center justify-between gap-3 pl-4 pr-3"
              >
                <span className="truncate text-[17px] text-ink">{person.display_name}</span>
                <Button
                  compact
                  tone="plain"
                  onClick={() => stores.toast.guard(() => stores.friends.unblock(person.id))}
                >
                  Unblock
                </Button>
              </li>
            ))}
          </ListGroup>
        )}
        <ListGroup presses="slide">
          <ActionRow
            icon="chevronRight"
            label="Log out"
            danger
            onPress={() => (user?.is_guest ? setLeaving(true) : void logOut())}
          />
        </ListGroup>
      </div>
    </Sheet>
  );
}
