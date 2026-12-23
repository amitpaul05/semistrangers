"use client";

import type { ComponentProps } from "react";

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
const PASSWORD = { type: "password", maxLength: 128 };

const FORMS: Record<Way, { submitLabel: string; fields: Fields }> = {
  signup: {
    submitLabel: "Create account",
    fields: {
      username: {
        ...USERNAME,
        required: "Choose a username.",
        rules: [RULES.username],
        hint: "Private. You only use it to log in.",
      },
      display_name: {
        label: "Name",
        required: "Enter a name your friends will see.",
        hint: "This is what friends see. It doesn't have to be real.",
        autoComplete: "nickname",
        autoCapitalize: "words",
        maxLength: 30,
      },
      password: {
        ...PASSWORD,
        label: "Password",
        required: "Choose a password.",
        rules: NEW_PASSWORD_RULES,
        hint: "At least 8 characters.",
        autoComplete: "new-password",
      },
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

export function EntryForm({ way }: { way: Way }) {
  const { fields, submitLabel } = FORMS[way];
  return (
    <Form
      fields={fields}
      submitLabel={submitLabel}
      onSubmit={(values) => stores.session.enter(way, values as unknown as EntryValues[Way])}
    />
  );
}
