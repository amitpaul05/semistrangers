"use client";

import type { ComponentProps } from "react";

import { FRIEND_CODE } from "@/components/friends/CodeForm";
import { Form } from "@/components/ui/Form";
import { NEW_PASSWORD_RULES, RULES } from "@/lib/validation";
import type { EntryValues } from "@/services/account.service";
import { stores } from "@/stores";

type Way = keyof EntryValues;
type Fields = ComponentProps<typeof Form>["fields"];

const USERNAME = {
  label: "Username",
  required: "Enter your username.",
  autoComplete: "username",
  maxLength: 30,
};
const NAME = {
  label: "Name",
  required: "Enter a name your friends will see.",
  hint: "This is what friends see. It doesn't have to be real.",
  autoComplete: "nickname",
  autoCapitalize: "words",
  maxLength: 30,
};
const PASSWORD = { type: "password", maxLength: 128 };

const NEW_ACCOUNT: Fields = {
  username: {
    ...USERNAME,
    required: "Choose a username.",
    rules: [RULES.username],
    hint: "Private. You only use it to log in.",
  },
  display_name: NAME,
  password: {
    ...PASSWORD,
    label: "Password",
    required: "Choose a password.",
    rules: NEW_PASSWORD_RULES,
    hint: "At least 8 characters.",
    autoComplete: "new-password",
  },
};

const FORMS: Record<Way, { submitLabel: string; fields: Fields }> = {
  signup: {
    submitLabel: "Create account",
    fields: NEW_ACCOUNT,
  },
  save: {
    submitLabel: "Save my account",
    fields: NEW_ACCOUNT,
  },
  guest: {
    submitLabel: "Ask to chat",
    fields: {
      friend_code: FRIEND_CODE,
      display_name: { ...NAME, label: "Your name", hint: "It doesn't have to be real." },
    },
  },
  login: {
    submitLabel: "Log in",
    fields: {
      username: USERNAME,
      password: {
        ...PASSWORD,
        label: "Password",
        required: "Enter your password.",
        autoComplete: "current-password",
      },
    },
  },
  recover: {
    submitLabel: "Set new password",
    fields: {
      username: USERNAME,
      recovery_code: {
        label: "Recovery code",
        required: "Enter your recovery code.",
        rules: [RULES.recoveryCode],
        maxLength: 20,
        hint: "The code you saved when you signed up.",
        placeholder: "XXXX-XXXX-XXXX",
        autoComplete: "off",
        format: (value) => value.toUpperCase(),
      },
      new_password: {
        ...PASSWORD,
        label: "New password",
        required: "Choose a new password.",
        rules: NEW_PASSWORD_RULES,
        hint: "This logs out your other devices.",
        autoComplete: "new-password",
      },
    },
  },
};

interface EntryFormProps {
  way: Way;
  initial?: Record<string, string>;
}

export function EntryForm({ way, initial }: EntryFormProps) {
  const { fields, submitLabel } = FORMS[way];
  return (
    <Form
      fields={fields}
      initial={initial}
      submitLabel={submitLabel}
      onSubmit={(values) => stores.enter(way, values as unknown as EntryValues[Way])}
    />
  );
}
