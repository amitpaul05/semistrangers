import type { ReactNode } from "react";

interface StatusLabelProps {
  online: boolean;
  children?: ReactNode;
}

export function StatusLabel({ online, children }: StatusLabelProps) {
  return (
    <span className="flex min-w-0 items-center gap-1.5">
      <span
        aria-hidden
        className={`size-2 shrink-0 rounded-full transition-colors duration-300 ${
          online ? "bg-online" : "bg-sill"
        }`}
      />
      <span className="truncate">
        <span className={online ? "text-online" : undefined}>{online ? "Online" : "Offline"}</span>
        {children}
      </span>
    </span>
  );
}
