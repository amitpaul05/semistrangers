"use client";

import { motion } from "motion/react";

import { SPRING } from "@/lib/motion";

interface SwitchProps {
  on: boolean;
  busy?: boolean;
  disabled?: boolean;
  labelledBy: string;
  describedBy?: string;
  onChange: () => void;
}

export function Switch({
  on,
  busy = false,
  disabled = false,
  labelledBy,
  describedBy,
  onChange,
}: SwitchProps) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={on}
      aria-busy={busy}
      aria-labelledby={labelledBy}
      aria-describedby={describedBy}
      disabled={disabled || busy}
      onClick={onChange}
      className={`hit-area flex h-[31px] w-[51px] shrink-0 cursor-pointer items-center rounded-full p-0.5 transition-[opacity,background-color] duration-200 disabled:cursor-default disabled:opacity-50 ${
        on ? "justify-end bg-online" : "justify-start bg-faint"
      }`}
    >
      <motion.span
        layout
        transition={SPRING.squash}
        className="size-[27px] rounded-full bg-white shadow-sm"
      />
    </button>
  );
}
