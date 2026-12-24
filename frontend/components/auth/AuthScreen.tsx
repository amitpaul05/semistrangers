"use client";

import { useState } from "react";

import { InfoLinks } from "@/components/info/InfoLinks";
import { Button } from "@/components/ui/Button";
import { ElasticScroll } from "@/components/ui/ElasticScroll";
import { Sheet } from "@/components/ui/Sheet";
import { SITE } from "@/lib/site";
import type { EntryValues } from "@/services/account.service";

import { EntryForm } from "./EntryForm";
import { NightStreet } from "./NightStreet";

type Way = keyof EntryValues;

const TITLES: Record<Way, string> = {
  signup: "Create your account",
  login: "Log in",
  recover: "Use your recovery code",
};

/** Laid out by CSS alone, because it is shown before any JavaScript has run. */
export function AuthScreen() {
  const [way, setWay] = useState<Way | null>(null);

  return (
    <main className="flex h-full flex-col wide:flex-row">
      <div className="hidden wide:contents">
        <NightStreet />
      </div>
      <div className="flex min-h-0 min-w-0 flex-1 flex-col wide:justify-center wide:py-8">
        <div className="flex min-h-0 flex-1 flex-col wide:flex-initial">
          <ElasticScroll className="flex flex-col">
            <div className="wide:hidden">
              <NightStreet />
            </div>
            <div className="mx-auto w-full max-w-lg px-4 pt-8 wide:max-w-md wide:pt-0">
              <p className="mb-1 text-[17px] font-medium leading-6 text-lamp-text">{SITE.name}</p>
              <h1 className="text-[34px] font-semibold leading-[41px] tracking-[-0.01em] text-ink">
                Find each other again
              </h1>
              <p className="mt-2 text-[17px] leading-6 text-soft">
                For two people who met once on Two Strangers or another anonymous chat. Swap codes,
                see when the other one is around, and talk. When you leave, the chat is gone.
              </p>
              <p className="mt-2 text-[13px] leading-[18px] text-faint">
                Not connected to Two Strangers.
              </p>
              <div className="mt-2">
                <InfoLinks />
              </div>
            </div>
          </ElasticScroll>
        </div>
        <div className="safe-bottom mx-auto w-full max-w-lg space-y-2 px-4 pt-4 wide:max-w-md wide:pt-8">
          <Button tone="primary" wide onClick={() => setWay("signup")}>
            Create account
          </Button>
          <Button tone="plain" wide onClick={() => setWay("login")}>
            I already have one
          </Button>
        </div>
      </div>

      <Sheet open={way !== null} title={way ? TITLES[way] : ""} onClose={() => setWay(null)}>
        {way && <EntryForm key={way} way={way} />}
        {way === "login" && (
          <Button tone="plain" wide onClick={() => setWay("recover")}>
            I forgot my password
          </Button>
        )}
      </Sheet>
    </main>
  );
}
