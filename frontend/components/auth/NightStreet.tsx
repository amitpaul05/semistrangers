"use client";

import { useEffect, useState } from "react";

import { FriendWindow } from "@/components/ui/FriendWindow";

const WINDOWS = [3, 0, 2, 4, 1, 5, 3, 0, 2, 4, 1, 3];
const HOME = [5, 10];
const FIRST_LIGHT_MS = 500;
const SECOND_LIGHT_MS = 1300;

/** Two people in one dark street, each with a light on. */
export function NightStreet() {
  const [lights, setLights] = useState(0);

  useEffect(() => {
    const timers = [FIRST_LIGHT_MS, SECOND_LIGHT_MS].map((delay, index) =>
      setTimeout(() => setLights(index + 1), delay),
    );
    return () => timers.forEach(clearTimeout);
  }, []);

  return (
    <div
      aria-hidden
      className="safe-top bg-card wide:flex wide:w-1/2 wide:flex-col wide:justify-center wide:border-r wide:border-line"
    >
      <div className="mx-auto grid w-full max-w-lg grid-cols-4 wide:max-w-md wide:gap-y-12 justify-items-center gap-y-6 px-6 pb-8 pt-10 [@media(max-height:700px)]:pt-6 [@media(max-height:700px)]:[&>*:nth-child(-n+4)]:hidden [@media(max-height:600px)]:pb-6 [@media(max-height:600px)]:[&>*:nth-child(n+9)]:hidden">
        {WINDOWS.map((seed, index) => (
          <FriendWindow
            key={index}
            seed={seed}
            size={56}
            lit={HOME.slice(0, lights).includes(index)}
          />
        ))}
      </div>
      <div className="h-px bg-line-strong wide:hidden" />
    </div>
  );
}
