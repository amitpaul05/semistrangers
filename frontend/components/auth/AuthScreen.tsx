"use client";

import { useState } from "react";

import { Button } from "@/components/ui/Button";
import { ElasticScroll } from "@/components/ui/ElasticScroll";
import { Sheet } from "@/components/ui/Sheet";
import { useIsWide } from "@/hooks/useIsWide";
import type { EntryValues } from "@/services/account.service";

import { EntryForm } from "./EntryForm";
import { NightStreet } from "./NightStreet";

type Way = keyof EntryValues;

const TITLES: Record<Way, string> = {
  signup: "Create your account",
  login: "Log in",
  recover: "Use your recovery code",
};

export function AuthScreen() {
  const [way, setWay] = useState<Way | null>(null);
  const isWide = useIsWide();

  const actions = (
    <div className="safe-bottom mx-auto w-full max-w-lg space-y-2 px-4 pt-4 wide:max-w-md wide:pt-8">
      <Button tone="primary" wide onClick={() => setWay("signup")}>
        Create account
      </Button>
      <Button tone="plain" wide onClick={() => setWay("login")}>
        I already have one
      </Button>
    </div>
  );

  return (
    <main className="flex h-full flex-col wide:flex-row">
      {isWide && <NightStreet />}
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        <ElasticScroll className="flex flex-col wide:justify-center wide:py-8">
          {!isWide && <NightStreet />}
          <div className="mx-auto w-full max-w-lg px-4 pt-8 wide:max-w-md wide:pt-0">
            <h1 className="text-[34px] font-semibold leading-[41px] tracking-[-0.01em] text-ink">
              Find each other again
            </h1>
            <p className="mt-2 text-[17px] leading-6 text-soft">
              For two people who met once in an anonymous chat. Swap codes, see when the other one
              is around, and talk. When you leave, the chat is gone.
            </p>
          </div>
          {isWide && actions}
        </ElasticScroll>
        {!isWide && actions}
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
