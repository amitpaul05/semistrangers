"use client";

import { useForm } from "@/hooks/useForm";
import type { Rule } from "@/lib/validation";

import { Button } from "./Button";
import { TextField, type TextFieldProps } from "./TextField";

interface FieldSpec extends Omit<TextFieldProps, "value" | "error" | "onChange" | "name" | "required"> {
  /** What to say when it is left empty. Without it the field is optional. */
  required?: string;
  rules?: Rule[];
  format?: (value: string) => string;
}

interface FormProps<Name extends string> {
  fields: Record<Name, FieldSpec>;
  initial?: Partial<Record<Name, string>>;
  submitLabel: string;
  onSubmit: (values: Record<Name, string>) => Promise<unknown>;
}

/** Every form in the app: described by its fields, with errors shown next to them. */
export function Form<Name extends string>({
  fields,
  initial,
  submitLabel,
  onSubmit,
}: FormProps<Name>) {
  const names = Object.keys(fields) as Name[];
  const values = Object.fromEntries(names.map((name) => [name, initial?.[name] ?? ""]));
  const check = (name: Name, current: Record<Name, string>) => {
    const { required, rules = [] } = fields[name];
    if (!current[name].trim()) return required;
    for (const rule of rules) {
      const problem = rule(current[name], current);
      if (problem) return problem;
    }
  };
  const form = useForm(values as Record<Name, string>, check, onSubmit);

  return (
    <form onSubmit={form.handleSubmit} noValidate className="space-y-4">
      {names.map((name) => {
        const { required, rules, format, ...field } = fields[name];
        return (
          <TextField
            key={name}
            {...field}
            name={name}
            required={!!required}
            value={form.values[name]}
            error={form.errors[name]}
            onChange={(value) => form.change(name, format ? format(value) : value)}
            onBlur={() => form.leave(name)}
          />
        );
      })}
      {form.failure && (
        <p role="alert" className="text-[15px] leading-5 text-danger">
          {form.failure}
        </p>
      )}
      <Button type="submit" tone="primary" wide busy={form.busy}>
        {submitLabel}
      </Button>
    </form>
  );
}
