"use client";

import { Form } from "@/components/ui/Form";
import { RULES } from "@/lib/validation";

export const FRIEND_CODE = {
  label: "Their code",
  required: "Enter your friend's code.",
  rules: [RULES.friendCode],
  placeholder: "X9K-2M4",
  autoComplete: "off",
  maxLength: 9,
  format: (value: string) => value.toUpperCase(),
};

interface CodeFormProps {
  label?: string;
  onSubmit: (friendCode: string) => Promise<void>;
}

export function CodeForm({ label = FRIEND_CODE.label, onSubmit }: CodeFormProps) {
  return (
    <Form
      fields={{ friend_code: { ...FRIEND_CODE, label } }}
      submitLabel="Ask to chat"
      onSubmit={({ friend_code }) => onSubmit(friend_code)}
    />
  );
}
