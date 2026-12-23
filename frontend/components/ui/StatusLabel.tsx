import type { ReactNode } from "react";

interface StatusLabelProps {
  online: boolean;
  /** In a chat that is still waiting for them. */
  reconnecting?: boolean;
  children?: ReactNode;
}

export function StatusLabel({ online, reconnecting = false, children }: StatusLabelProps) {
  const away = reconnecting ? "Reconnecting" : "Offline";
  return (
    <span className="flex min-w-0 items-center gap-1.5">
      <span
        aria-hidden
        className={`size-2 shrink-0 rounded-full transition-colors duration-300 ${
          online ? "bg-online" : "bg-sill"
        }`}
      />
      <span className="truncate">
        <span className={online ? "text-online" : undefined}>{online ? "Online" : away}</span>
        {children}
      </span>
    </span>
  );
}
