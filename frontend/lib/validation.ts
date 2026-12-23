export type FormValues = Record<string, string>;

/** Returns what is wrong with the value, or null when it is fine. */
export type Rule = (value: string, values: FormValues) => string | null;

const MIN_PASSWORD_LENGTH = 8;

/** Codes are read out loud and retyped, so spaces and dashes don't count. */
const codeOf =
  (length: number, message: string): Rule =>
  (value) =>
    value.replace(/[^a-z0-9]/gi, "").length === length ? null : message;

/** Mirrors the server, which has the last word. */
export const RULES = {
  username: (value) =>
    /^[a-z0-9_]{3,30}$/i.test(value.trim())
      ? null
      : "Use 3 to 30 letters, numbers or underscores.",
  passwordLength: (value) =>
    value.length >= MIN_PASSWORD_LENGTH ? null : `Use at least ${MIN_PASSWORD_LENGTH} characters.`,
  passwordNotNumeric: (value) =>
    /^\d+$/.test(value) ? "Add a letter or symbol, not only numbers." : null,
  passwordNotUsername: (value, { username }) =>
    value.toLowerCase() === username?.trim().toLowerCase()
      ? "Your password can't be your username."
      : null,
  friendCode: codeOf(6, "Codes have 6 characters, like X9K-2M4."),
  recoveryCode: codeOf(12, "Recovery codes have 12 characters."),
} satisfies Record<string, Rule>;

export const NEW_PASSWORD_RULES: Rule[] = [
  RULES.passwordLength,
  RULES.passwordNotNumeric,
  RULES.passwordNotUsername,
];
