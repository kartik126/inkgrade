/**
 * Teacher registration page — creates a new account and redirects to login.
 */
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { authApi } from "@/lib/api";

const registerSchema = z.object({
  full_name: z.string().min(2, "Name must be at least 2 characters"),
  email: z.string().email("Enter a valid email"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

type RegisterForm = z.infer<typeof registerSchema>;

function FormField({
  id,
  label,
  type,
  placeholder,
  autoComplete,
  error,
  inputProps,
}: {
  id: string;
  label: string;
  type: string;
  placeholder: string;
  autoComplete: string;
  error?: string;
  inputProps: React.InputHTMLAttributes<HTMLInputElement>;
}) {
  return (
    <div>
      <label
        className="block text-[13px] font-medium mb-[6px]"
        style={{ color: "var(--text-primary)" }}
        htmlFor={id}
      >
        {label}
      </label>
      <input
        id={id}
        type={type}
        autoComplete={autoComplete}
        placeholder={placeholder}
        {...inputProps}
        className="w-full rounded-md px-3 text-body outline-none transition-all"
        style={{
          height: "36px",
          background: "var(--bg-surface)",
          border: error ? "0.5px solid #8C1A1A" : "0.5px solid var(--border-strong)",
          color: "var(--text-primary)",
        }}
        onFocus={(e) => {
          e.target.style.border = "2px solid var(--border-focus)";
        }}
        onBlur={(e) => {
          e.target.style.border = error
            ? "0.5px solid #8C1A1A"
            : "0.5px solid var(--border-strong)";
        }}
      />
      {error && (
        <p className="mt-1 text-small" style={{ color: "#8C1A1A" }}>
          {error}
        </p>
      )}
    </div>
  );
}

export default function RegisterPage() {
  const router = useRouter();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (data: RegisterForm) => {
    setServerError(null);
    try {
      await authApi.register(data);
      router.push("/login?registered=1");
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data
          ?.detail ?? "Registration failed. Try again.";
      setServerError(msg);
    }
  };

  return (
    <div
      className="w-full max-w-sm rounded-lg p-8"
      style={{
        background: "var(--bg-surface)",
        border: "0.5px solid var(--border-default)",
      }}
    >
      {/* Logo */}
      <div className="mb-6 flex items-center gap-2">
        <span
          className="h-2 w-2 rounded-full"
          style={{ background: "#1B2A4A" }}
        />
        <span
          className="text-sm font-bold tracking-[0.5px]"
          style={{ color: "#1B2A4A" }}
        >
          Grade<span style={{ color: "#1A7A55" }}>AI</span>
        </span>
      </div>

      <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
        Create account
      </h1>
      <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
        Start grading smarter.
      </p>

      <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4" noValidate>
        <FormField
          id="full_name"
          label="Full name"
          type="text"
          placeholder="Jane Smith"
          autoComplete="name"
          error={errors.full_name?.message}
          inputProps={register("full_name")}
        />
        <FormField
          id="email"
          label="Email"
          type="email"
          placeholder="you@school.edu"
          autoComplete="email"
          error={errors.email?.message}
          inputProps={register("email")}
        />
        <FormField
          id="password"
          label="Password"
          type="password"
          placeholder="Min. 8 characters"
          autoComplete="new-password"
          error={errors.password?.message}
          inputProps={register("password")}
        />

        {serverError && (
          <p
            className="rounded-md px-3 py-2 text-small"
            style={{
              background: "#FEF2F2",
              color: "#8C1A1A",
              border: "0.5px solid #FDDEDE",
            }}
          >
            {serverError}
          </p>
        )}

        <button
          type="submit"
          disabled={isSubmitting}
          className="w-full rounded-md text-body font-medium text-white transition-all"
          style={{
            height: "36px",
            background: "#1B2A4A",
            opacity: isSubmitting ? 0.6 : 1,
          }}
          onMouseEnter={(e) => {
            if (!isSubmitting) (e.target as HTMLButtonElement).style.background = "#0F1E38";
          }}
          onMouseLeave={(e) => {
            if (!isSubmitting) (e.target as HTMLButtonElement).style.background = "#1B2A4A";
          }}
        >
          {isSubmitting ? "Creating account…" : "Create account"}
        </button>
      </form>

      <p className="mt-5 text-center text-small" style={{ color: "var(--text-muted)" }}>
        Already have an account?{" "}
        <Link
          href="/login"
          className="font-medium"
          style={{ color: "var(--text-primary)" }}
        >
          Sign in
        </Link>
      </p>
    </div>
  );
}
