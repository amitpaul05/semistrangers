"use client";

import type { ReactNode } from "react";

import { useRowPress } from "@/hooks/useRowPress";

import { StretchHighlight } from "./StretchHighlight";

interface ListGroupProps {
  title?: string;
  footer?: string;
  /** For lists whose rows are buttons. "slide" also picks the row a finger is lifted from. */
  presses?: "tap" | "slide";
  children: ReactNode;
}

/** An iOS inset grouped list. */
export function ListGroup({ title, footer, presses, children }: ListGroupProps) {
  const { target, handlers } = useRowPress(presses ?? "tap");
  return (
    <section>
      {title && <h2 className="px-4 pb-2 text-[15px] font-medium leading-5 text-faint">{title}</h2>}
      <div
        {...(presses && handlers)}
        className={`list-surface relative overflow-hidden rounded-[18px] bg-card ${
          presses === "slide" ? "touch-none" : ""
        }`}
      >
        {presses && (
          <StretchHighlight target={target} radius={14} inset={4} className="bg-line" />
        )}
        <ul className="list-group relative">{children}</ul>
      </div>
      {footer && <p className="px-4 pt-2 text-[13px] leading-[18px] text-faint">{footer}</p>}
    </section>
  );
}
