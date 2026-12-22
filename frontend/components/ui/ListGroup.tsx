import type { ReactNode } from "react";

interface ListGroupProps {
  title?: string;
  footer?: string;
  children: ReactNode;
}

/** An iOS inset grouped list. */
export function ListGroup({ title, footer, children }: ListGroupProps) {
  return (
    <section>
      {title && <h2 className="px-4 pb-2 text-[15px] font-medium leading-5 text-faint">{title}</h2>}
      <ul className="list-group overflow-hidden rounded-[18px] bg-card">{children}</ul>
      {footer && <p className="px-4 pt-2 text-[13px] leading-[18px] text-faint">{footer}</p>}
    </section>
  );
}
