"use client";

import { AnimatePresence, motion, MotionConfig } from "motion/react";
import { useEffect } from "react";

import { AuthScreen } from "@/components/auth/AuthScreen";
import { RecoveryCodeSheet } from "@/components/auth/RecoveryCodeSheet";
import { SaveAccountSheet } from "@/components/auth/SaveAccountSheet";
import { ChatScreen } from "@/components/chat/ChatScreen";
import { HomeScreen } from "@/components/friends/HomeScreen";
import { IdlePane } from "@/components/friends/IdlePane";
import { Button } from "@/components/ui/Button";
import { Overlays } from "@/components/ui/Overlays";
import { Toast } from "@/components/ui/Toast";
import { useIsWide } from "@/hooks/useIsWide";
import { useStore } from "@/hooks/useStore";
import { useViewportFit } from "@/hooks/useViewportFit";
import { FADE, SPRING } from "@/lib/motion";
import { stores } from "@/stores";

export function App() {
  const { status } = useStore(stores.session);
  const { room } = useStore(stores.chat);
  const isWide = useIsWide();
  useViewportFit();
  useEffect(() => stores.start(), []);

  const welcoming = status === "loading" || status === "out";
  const covered =!!room && !isWide;
  const chatAway = isWide ? { x: 0, opacity: 0 } : { x: "100%", opacity: 1 };

  return (
    <MotionConfig reducedMotion="user">
      <div className="app-shell">
        <Overlays>
          <AnimatePresence initial={false}>
            <motion.div
              key={welcoming ? "welcome" : status}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={FADE}
              className={`absolute inset-0 ${status === "loading" ? "until-known" : ""}`}
            >
              {welcoming && <AuthScreen />}
              {status === "unreachable" && <Unreachable />}
              {status === "in" && (
                <div className="h-full wide:flex">
                  {/* Like iOS navigation: the list slides back a little as the chat covers it. */}
                  <motion.div
                    inert={covered}
                    initial={false}
                    animate={{ x: covered ? "-28%" : "0%", opacity: covered ? 0.5 : 1 }}
                    transition={SPRING.screen}
                    className="h-full wide:w-(--sidebar) wide:shrink-0 wide:border-r wide:border-line"
                  >
                    <HomeScreen />
                  </motion.div>
                  {isWide && !room && <IdlePane />}
                </div>
              )}
            </motion.div>
          </AnimatePresence>

          <AnimatePresence>
            {room && (
              <motion.div
                key={room.id}
                initial={chatAway}
                animate={{ x: 0, opacity: 1 }}
                exit={chatAway}
                transition={isWide ? FADE : SPRING.screen}
                className="absolute inset-0 z-30 shadow-2xl wide:left-(--sidebar) wide:shadow-none"
              >
                <ChatScreen room={room} />
              </motion.div>
            )}
          </AnimatePresence>

          <SaveAccountSheet />
          <RecoveryCodeSheet />
          <Toast />
        </Overlays>
      </div>
    </MotionConfig>
  );
}

function Unreachable() {
  return (
    <main className="mx-auto flex h-full max-w-lg flex-col justify-center gap-6 px-4">
      <p className="text-center text-[17px] leading-6 text-soft">
        Can&apos;t reach the server. Check your connection.
      </p>
      <Button tone="primary" wide onClick={() => stores.session.refresh()}>
        Try again
      </Button>
    </main>
  );
}
