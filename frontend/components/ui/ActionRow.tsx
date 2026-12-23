"use client";

import { motion } from "motion/react";

import { Icon, type IconName } from "./Icon";
import { PressPop } from "./PressPop";

interface ActionRowProps {
  icon: IconName;
  label: string;
  danger?: boolean;
  onPress: () => void;
}

export function ActionRow({ icon, label, danger = false, onPress }: ActionRowProps) {
  return (
    <li>
      <motion.button
        type="button"
        onClick={onPress}
        whileTap="pressed"
        className={`flex min-h-[50px] w-full cursor-pointer select-none items-center justify-between gap-3 px-4 text-left text-[17px] ${
          danger ? "text-danger" : "text-ink"
        }`}
      >
        {label}
        <PressPop>
          <Icon name={icon} size={22} />
        </PressPop>
      </motion.button>
    </li>
  );
}
