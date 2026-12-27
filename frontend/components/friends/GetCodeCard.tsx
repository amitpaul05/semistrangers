"use client";

import { Button } from "@/components/ui/Button";
import { useStore } from "@/hooks/useStore";
import { stores } from "@/stores";

/** Where an account shows its code, a guest sees what they are missing. */
export function GetCodeCard() {
  useStore(stores.friends);
  const friend = stores.friends.firstName;

  return (
    <section className="flex items-center justify-between gap-4 rounded-[18px] bg-card py-3 pl-4 pr-3">
      <div className="min-w-0">
        <h2 className="text-[17px] font-medium leading-[22px] text-ink">Get your own code</h2>
        <p className="mt-0.5 text-[15px] leading-5 text-faint">
          {friend ? `Save your account so you don't lose ${friend}.` : "Save your account to get one."}{" "}
          Until then, it only works in this browser.
        </p>
      </div>
      <Button compact tone="lit" onClick={() => stores.session.startSaving()}>
        Save
      </Button>
    </section>
  );
}
