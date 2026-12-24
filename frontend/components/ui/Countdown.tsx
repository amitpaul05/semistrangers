"use client";

import { motion } from "motion/react";
import { useState } from "react";

import type { Invite } from "@/stores/lobby.store";

/** Drains as an invite runs out, and picks up where it was after a reconnect. */
export function Countdown({ invite }: { invite: Invite }) {
  return (
    <div aria-hidden className="h-1 overflow-hidden rounded-full bg-line">
      <Bar key={invite.expiresAt} invite={invite} />
    </div>
  );
}

function Bar({ invite }: { invite: Invite }) {
  const [msLeft] = useState(() => Math.max(0, invite.expiresAt - Date.now()));

  return (
    <motion.div
      className="h-full origin-left rounded-full bg-lamp"
      initial={{ scaleX: Math.min(1, msLeft / invite.lastsMs) }}
      animate={{ scaleX: 0 }}
      transition={{ duration: msLeft / 1000, ease: "linear" }}
    />
  );
}
