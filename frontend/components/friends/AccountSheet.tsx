"use client";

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

  const save = () => {
    onClose();
    stores.session.startSaving();
  };

  return (
    <Sheet open={open} title={user?.display_name ?? ""} onClose={onClose}>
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
        {/* A guest has no password, so there would be no way back in. */}
        {!user?.is_guest && (
          <ListGroup presses="slide">
            <ActionRow
              icon="chevronRight"
              label="Log out"
              danger
              onPress={() => stores.toast.guard(() => stores.session.logOut())}
            />
          </ListGroup>
        )}
      </div>
    </Sheet>
  );
}
