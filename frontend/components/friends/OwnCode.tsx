"use client";

import { Button } from "@/components/ui/Button";
import { Icon } from "@/components/ui/Icon";
import { useStore } from "@/hooks/useStore";
import { Clipboard } from "@/lib/clipboard";
import { stores } from "@/stores";

export function OwnCode() {
  const { user } = useStore(stores.session);
  const code = user?.friend_code ?? "";

  const share = async () => {
    const notice = await Clipboard.share(code);
    if (notice) stores.toast.show(notice);
  };

  return (
    <section className="flex items-center justify-between gap-3 rounded-[18px] bg-card py-3 pl-4 pr-3">
      <div>
        <h2 className="text-[13px] leading-[18px] text-faint">Your code</h2>
        <p className="select-all text-[22px] font-semibold leading-7 tabular-nums tracking-[0.02em] text-ink">
          {code}
        </p>
      </div>
      <Button compact onClick={share}>
        <Icon name="share" size={18} />
        Share
      </Button>
    </section>
  );
}
