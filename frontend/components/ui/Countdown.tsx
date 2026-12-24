"use client";

import { motion } from "motion/react";

import type { Invite } from "@/stores/lobby.store";

/** Drains as an invite runs out, starting full with whatever time is left. */
export function Countdown({ invite }: { invite: Invite }) {
  return (
    <div aria-hidden className="h-1 overflow-hidden rounded-full bg-line">
      <motion.div
        key={invite.expiresAt}
        className="h-full origin-left rounded-full bg-lamp"
        initial={{ scaleX: 1 }}
        animate={{ scaleX: 0 }}
        transition={{ duration: invite.seconds, ease: "linear" }}
      />
    </div>
  );
}
