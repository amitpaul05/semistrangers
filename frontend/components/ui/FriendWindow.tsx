"use client";

import { motion } from "motion/react";
import { memo, type ReactNode } from "react";

import { SPRING } from "@/lib/motion";

interface FriendWindowProps {
  /** Decides what stands in the window, so a friend always has the same one. */
  seed: number;
  lit: boolean;
  size?: number;
}

const SCENES: ReactNode[] = [
  <path key="curtains" d="M5 5h9c0 12-2 24-9 30zM39 5h-9c0 12 2 24 9 30z" />,
  <path
    key="cat"
    d="M14 43c-1-7 1-11 5-13l-1-6 4 3h3l4-3-1 6c4 2 6 6 5 13zM33 43c4 0 5-3 4-7l2 1c1 4-1 7-4 7z"
  />,
  <path
    key="plant"
    d="M17 43l-2-8h14l-2 8zM21 35c0-6-3-9-8-10 0 5 3 9 8 10zM22 35c-1-8 1-13 6-17 2 7 0 13-6 17zM23 35c2-4 5-6 9-6-1 4-4 6-9 6z"
  />,
  <path key="blind" d="M5 5h34v3H5zM5 10h34v2H5zM5 14h34v2H5zM5 18h34v2H5zM21.5 20h1v6h-1z" />,
  <path
    key="lamp"
    d="M22 5h1v9h-1zM15 22l4-8h7l4 8zM12 43v-4h20v4zM15 39v-5h6v5zM16 34v-3h5v3z"
  />,
  <path key="person" d="M22 21a5 5 0 110 10 5 5 0 010-10zM12 43c0-7 4-11 10-11s10 4 10 11z" />,
];

/** A friend is a window across the street. The light is on when they are home. */
export const FriendWindow = memo(function FriendWindow({
  seed,
  lit,
  size = 44,
}: FriendWindowProps) {
  const scene = SCENES[seed % SCENES.length];
  return (
    <svg
      aria-hidden
      width={size}
      height={size * (52 / 44)}
      viewBox="0 0 44 52"
      className="shrink-0"
    >
      <rect x="1" y="1" width="42" height="46" rx="9" className="fill-frame" />
      <rect x="5" y="5" width="34" height="38" rx="5" className="fill-pane" />
      <motion.g
        initial={false}
        animate={{ opacity: lit ? 1 : 0 }}
        transition={{ duration: lit ? 0.5 : 0.25 }}
      >
        <rect x="5" y="5" width="34" height="38" rx="5" className="fill-lamp" />
      </motion.g>
      <g className={lit ? "fill-silhouette" : "fill-silhouette-dark"}>{scene}</g>
      <path d="M22 5v38M5 21h34" className="stroke-frame" strokeWidth="2" />
      <motion.rect
        x="0"
        y="47"
        width="44"
        height="4"
        rx="2"
        initial={false}
        animate={{ scaleX: lit ? 1 : 0.9 }}
        transition={SPRING.pop}
        className="fill-sill"
      />
    </svg>
  );
});
