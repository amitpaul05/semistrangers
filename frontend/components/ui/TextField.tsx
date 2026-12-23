"use client";

import { type InputHTMLAttributes, useId, useState } from "react";

import { IconButton } from "./IconButton";

export interface TextFieldProps
  extends Omit<InputHTMLAttributes<HTMLInputElement>, "onChange" | "value"> {
  label: string;
  value: string;
  hint?: string;
  error?: string;
  onChange: (value: string) => void;
}

export function TextField({
  label,
  hint,
  error,
  onChange,
  type = "text",
  ...input
}: TextFieldProps) {
  const id = useId();
  const [revealed, setRevealed] = useState(false);
  const isPassword = type === "password";
  const note = error ?? hint;

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-[15px] font-medium text-soft">
        {label}
        {input.required && (
          <span aria-hidden className="ml-0.5 text-danger">
            *
          </span>
        )}
      </label>
      <div
        className={`flex items-center rounded-xl bg-raised ring-inset transition-shadow duration-150 focus-within:ring-2 ${
          error ? "ring-2 ring-danger" : "focus-within:ring-lamp-text"
        }`}
      >
        <input
          id={id}
          type={isPassword && revealed ? "text" : type}
          onChange={(event) => onChange(event.target.value)}
          aria-invalid={!!error}
          aria-describedby={note ? `${id}-note` : undefined}
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          className="h-[50px] min-w-0 flex-1 bg-transparent px-4 text-[17px] text-ink outline-none placeholder:text-faint"
          {...input}
        />
        {isPassword && (
          <IconButton
            icon={revealed ? "eyeOff" : "eye"}
            label={revealed ? "Hide password" : "Show password"}
            onPress={() => setRevealed(!revealed)}
            className="mr-1 text-faint"
          />
        )}
      </div>
      {note && (
        <p
          id={`${id}-note`}
          role={error ? "alert" : undefined}
          className={`mt-1.5 text-[14px] leading-5 ${error ? "text-danger" : "text-faint"}`}
        >
          {note}
        </p>
      )}
    </div>
  );
}
