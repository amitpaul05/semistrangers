"use client";

import { type FormEvent, useState } from "react";

import { ApiError } from "@/services/api";

type Values<Name extends string> = Record<Name, string>;

export interface FormControls<Name extends string> {
  values: Values<Name>;
  errors: Partial<Record<string, string>>;
  failure: string | null;
  busy: boolean;
  change: (name: Name, value: string) => void;
  leave: (name: Name) => void;
  handleSubmit: (event: FormEvent<HTMLFormElement>) => Promise<void>;
}

export function useForm<Name extends string>(
  initial: Values<Name>,
  check: (name: Name, values: Values<Name>) => string | undefined,
  submit: (values: Values<Name>) => Promise<unknown>,
): FormControls<Name> {
  const [values, setValues] = useState(initial);
  const [errors, setErrors] = useState<Partial<Record<string, string>>>({});
  const [failure, setFailure] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const names = Object.keys(initial) as Name[];

  const change = (name: Name, value: string) => {
    const next = { ...values, [name]: value };
    setValues(next);
    setErrors((current) => ({ ...current, [name]: current[name] && check(name, next) }));
    setFailure(null);
  };

  /** An empty field is only an error once someone tries to submit it. */
  const leave = (name: Name) => {
    if (values[name].trim() && !errors[name]) {
      setErrors((current) => ({ ...current, [name]: check(name, values) }));
    }
  };

  const showErrors = (form: HTMLFormElement, found: Partial<Record<string, string>>) => {
    setErrors(found);
    const first = names.find((name) => found[name]);
    if (first) form.querySelector<HTMLInputElement>(`[name="${first}"]`)?.focus();
    return first !== undefined;
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    setFailure(null);
    if (showErrors(form, Object.fromEntries(names.map((name) => [name, check(name, values)])))) {
      return;
    }
    setBusy(true);
    try {
      await submit(values);
    } catch (cause) {
      const error = cause instanceof ApiError ? cause : new ApiError(0, "Something went wrong.");
      if (!showErrors(form, error.fields)) setFailure(error.message);
    } finally {
      setBusy(false);
    }
  };

  return { values, errors, failure, busy, change, leave, handleSubmit };
}
