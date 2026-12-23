"use client";

import { Button } from "@/components/ui/Button";
import { Sheet } from "@/components/ui/Sheet";
import { useStore } from "@/hooks/useStore";
import { Clipboard } from "@/lib/clipboard";
import { stores } from "@/stores";

export function RecoveryCodeSheet() {
  const { recoveryCode } = useStore(stores.session);

  const copy = async () => {
    const copied = await Clipboard.copy(recoveryCode ?? "");
    stores.toast.show(copied ? "Copied. Keep it somewhere safe." : "Couldn't copy. Write it down.");
  };

  return (
    <Sheet open={!!recoveryCode} title="Save your recovery code">
      <p className="text-[17px] leading-6 text-soft">
        We have no email or phone number for you. If you forget your password, this code is the only
        way back in, and we show it once.
      </p>
      <p className="my-6 select-all rounded-[14px] bg-raised py-5 text-center text-[26px] font-semibold tabular-nums tracking-[0.04em] text-ink">
        {recoveryCode}
      </p>
      <div className="space-y-2">
        <Button tone="primary" wide onClick={copy}>
          Copy code
        </Button>
        <Button tone="plain" wide onClick={() => stores.session.dismissRecoveryCode()}>
          I saved it
        </Button>
      </div>
    </Sheet>
  );
}
