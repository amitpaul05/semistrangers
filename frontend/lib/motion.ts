import type { Transition } from "motion/react";

/** Every movement in the app uses one of these, so it all shares one feel. */
export const SPRING = {
  /** Screens and sheets: quick, with barely any overshoot, like iOS navigation. */
  screen: { type: "spring", stiffness: 380, damping: 38, mass: 1 },
  /** Bubbles, buttons and icons: a small visible bounce. */
  pop: { type: "spring", stiffness: 520, damping: 26, mass: 0.8 },
  /** A pressed button: soft, and slow enough to be seen stretching back. */
  squash: { type: "spring", stiffness: 480, damping: 14, mass: 0.8 },
  /** Content settling back after a rubber-band pull. */
  settle: { type: "spring", stiffness: 210, damping: 25, mass: 1 },
} satisfies Record<string, Transition>;

export const FADE: Transition = { duration: 0.18, ease: [0.22, 1, 0.36, 1] };
