"use client";

import { motion } from "motion/react";

import { SPRING } from "@/lib/motion";

import { Icon, type IconName } from "./Icon";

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
      whileTap={{ scale: 0.86 }}
      transition={SPRING.pop}
      className={`flex size-11 shrink-0 cursor-pointer items-center justify-center rounded-full transition-colors duration-150 hover:bg-line ${className}`}
    >
      <Icon name={icon} />
    </motion.button>
  );
}
