"use client";

import { AnimatePresence, motion, type PanInfo, useDragControls } from "motion/react";
import { type ReactNode, useRef } from "react";
import { createPortal } from "react-dom";

import { useDialogFocus } from "@/hooks/useDialogFocus";
import { useIsWide } from "@/hooks/useIsWide";
import { FADE, SPRING } from "@/lib/motion";

import { IconButton } from "./IconButton";
import { useOverlayLayer } from "./Overlays";

const CLOSE_DISTANCE = 110;
const CLOSE_SPEED = 550;

interface SheetProps {
  open: boolean;
  title: string;
  /** Leave out when the user has to choose one of the sheet's own buttons. */
  onClose?: () => void;
  children: ReactNode;
}

/** Slides up from the bottom on a phone, opens as a centred dialog on a wide screen. */
export function Sheet({ open, title, onClose, children }: SheetProps) {
  const panel = useRef<HTMLDivElement>(null);
  const drag = useDragControls();
  const isWide = useIsWide();
  const layer = useOverlayLayer();
  useDialogFocus(panel, open, onClose);

  const away = isWide ? { y: 8, scale: 0.97, opacity: 0 } : { y: "100%", scale: 1, opacity: 1 };

  const handleDragEnd = (_event: unknown, { offset, velocity }: PanInfo) => {
    if (offset.y > CLOSE_DISTANCE || velocity.y > CLOSE_SPEED) onClose?.();
  };

  const sheet = (
    <AnimatePresence>
      {open && (
        <div
          key="sheet"
          className="absolute inset-0 z-40 flex flex-col justify-end wide:justify-center"
        >
          <motion.div
            aria-hidden
            className="absolute inset-0 bg-black/55"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={FADE}
            onClick={onClose}
          />
          <motion.div
            ref={panel}
            role="dialog"
            aria-modal
            aria-label={title}
            tabIndex={-1}
            initial={away}
            animate={{ y: 0, scale: 1, opacity: 1 }}
            exit={away}
            transition={isWide ? FADE : SPRING.screen}
            drag={isWide ? false : "y"}
            dragListener={false}
            dragControls={drag}
            dragConstraints={{ top: 0, bottom: 0 }}
            dragElastic={{ top: 0.06, bottom: onClose ? 0.9 : 0.12 }}
            onDragEnd={handleDragEnd}
            className="sheet relative mx-auto flex w-full max-w-lg flex-col rounded-t-[26px] bg-card outline-none wide:max-w-[420px] wide:rounded-[20px] wide:px-2 wide:shadow-2xl"
          >
            <div
              onPointerDown={(event) => {
                if (!isWide) drag.start(event);
              }}
              className="shrink-0 cursor-grab touch-none px-4 pb-4 pt-2 wide:flex wide:min-h-[72px] wide:cursor-auto wide:items-center wide:justify-between wide:gap-3 wide:pt-4"
            >
              <div
                aria-hidden
                className="mx-auto mb-4 h-[5px] w-9 rounded-full bg-line-strong wide:hidden"
              />
              <h2 className="min-w-0 text-[22px] font-semibold leading-7 text-ink">{title}</h2>
              {isWide && onClose && (
                <IconButton icon="close" label="Close" onPress={onClose} className="-mr-2 text-faint" />
              )}
            </div>
            <div className="min-h-0 overflow-y-auto overscroll-contain px-4">{children}</div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );

  return isWide && layer ? createPortal(sheet, layer) : sheet;
}
