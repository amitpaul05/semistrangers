"use client";

import { type HTMLMotionProps, motion } from "motion/react";
import type { ReactNode } from "react";

import { SPRING } from "@/lib/motion";

import { Spinner } from "./Spinner";

const TONES = {
  primary: "bg-ink text-page",
  lit: "bg-lamp text-on-lamp",
  quiet: "bg-raised text-ink",
  plain: "text-soft",
  danger: "bg-raised text-danger",
} as const;

interface ButtonProps extends Omit<HTMLMotionProps<"button">, "children"> {
  tone?: keyof typeof TONES;
  wide?: boolean;
  compact?: boolean;
  busy?: boolean;
  children: ReactNode;
}

export function Button({
  tone = "quiet",
  wide = false,
  compact = false,
  busy = false,
  disabled,
  children,
  ...rest
}: ButtonProps) {
  const size = compact ? "hit-area h-9 rounded-full px-4 text-[15px]" : "h-[50px] rounded-[14px] px-5 text-[17px]";
  return (
    <motion.button
      type="button"
      whileTap={{ scaleX: 1.04, scaleY: 0.84 }}
      transition={SPRING.squash}
      disabled={disabled || busy}
      aria-busy={busy}
      className={`inline-flex shrink-0 cursor-pointer select-none items-center justify-center gap-2 font-medium transition-[opacity,background-color] duration-150 enabled:hover:opacity-85 disabled:cursor-default disabled:opacity-40 ${size} ${wide ? "w-full" : ""} ${TONES[tone]}`}
      {...rest}
    >
      {busy ? <Spinner /> : children}
    </motion.button>
  );
}
