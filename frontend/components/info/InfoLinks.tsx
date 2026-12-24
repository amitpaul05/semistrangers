import Link from "next/link";

import { type InfoPath, INFO_PAGES, INFO_PATHS } from "@/lib/site";

export function InfoLinks({ except }: { except?: InfoPath }) {
  return (
    <nav aria-label="About this site" className="flex flex-wrap gap-x-5">
      {INFO_PATHS.filter((path) => path !== except).map((path) => (
        <Link
          key={path}
          href={path}
          className="py-2.5 text-[15px] leading-5 text-soft underline decoration-line-strong underline-offset-4 hover:text-ink"
        >
          {INFO_PAGES[path].title}
        </Link>
      ))}
    </nav>
  );
}
