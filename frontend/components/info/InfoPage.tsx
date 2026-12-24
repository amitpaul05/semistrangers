import Link from "next/link";
import type { ReactNode } from "react";

import { FriendWindow } from "@/components/ui/FriendWindow";
import { type InfoPath, INFO_PAGES, SITE } from "@/lib/site";

import { InfoLinks } from "./InfoLinks";

interface InfoPageProps {
  path: InfoPath;
  children: ReactNode;
}

/** A page to read. It scrolls by itself, because the app keeps the body still. */
export function InfoPage({ path, children }: InfoPageProps) {
  const { title, description } = INFO_PAGES[path];

  return (
    <div className="safe-top h-dvh overflow-y-auto">
      <div className="mx-auto w-full max-w-lg px-4">
        <header className="py-4">
          <Link
            href="/"
            className="inline-flex items-center gap-2.5 py-1.5 text-[17px] font-medium text-lamp-text"
          >
            <FriendWindow seed={5} lit size={24} />
            {SITE.name}
          </Link>
        </header>

        <main className="pb-10 pt-4">
          <h1 className="text-[34px] font-semibold leading-[41px] tracking-[-0.01em] text-ink">
            {title}
          </h1>
          <p className="mt-2 text-[17px] leading-6 text-soft">{description}</p>
          {children}
          <Link
            href="/"
            className="mt-12 flex h-[50px] items-center justify-center rounded-[14px] bg-ink px-5 text-[17px] font-medium text-page transition-opacity duration-150 hover:opacity-85"
          >
            Open {SITE.name}
          </Link>
        </main>

        <footer className="safe-bottom border-t border-line pt-4">
          <InfoLinks except={path} />
          <p className="pb-4 pt-1 text-[13px] leading-[18px] text-faint">
            Not connected to Two Strangers.
          </p>
        </footer>
      </div>
    </div>
  );
}
