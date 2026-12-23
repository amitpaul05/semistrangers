"use client";

import { motion } from "motion/react";

import { Icon, type IconName } from "./Icon";
import { PressPop } from "./PressPop";

interface IconButtonProps {
  icon: IconName;
  label: string;
  onPress: () => void;
  className?: string;
}

export function IconButton({
  icon,
  label,
  onPress,
  className = "text-soft",
}: IconButtonProps) {
  return (
    <motion.button
      type="button"
      aria-label={label}
      onClick={onPress}
      whileTap="pressed"
      className={`flex size-11 shrink-0 cursor-pointer items-center justify-center rounded-full transition-colors duration-150 hover:bg-line ${className}`}
    >
      <PressPop>
        <Icon name={icon} />
      </PressPop>
    </motion.button>
  );
}
