/**
 * Teacher login page — email + password form, sets httpOnly cookie via backend.
 */
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { authApi } from "@/lib/api";
import { useAuthStore } from "@/store/auth";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email"),
  password: z.string().min(1, "Password is required"),
});

type LoginForm = z.infer<typeof loginSchema>;

export default function LoginPage() {
  const router = useRouter();
  const setUser = useAuthStore((s) => s.setUser);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (data: LoginForm) => {
    setServerError(null);
    try {
      const res = await authApi.login(data);
      setUser(res.data.user);
      router.push("/dashboard");
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data
          ?.detail ?? "Login failed. Check your credentials.";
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
        Sign in
      </h1>
      <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
        Welcome back, teacher.
      </p>

      <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4" noValidate>
        <div>
          <label
            className="block text-[13px] font-medium mb-[6px]"
            style={{ color: "var(--text-primary)" }}
            htmlFor="email"
          >
            Email
          </label>
          <input
            id="email"
            type="email"
            autoComplete="email"
            placeholder="you@school.edu"
            {...register("email")}
            className="w-full rounded-md px-3 text-body outline-none transition-all"
            style={{
              height: "36px",
              background: "var(--bg-surface)",
              border: errors.email
                ? "0.5px solid #8C1A1A"
                : "0.5px solid var(--border-strong)",
              color: "var(--text-primary)",
            }}
            onFocus={(e) => {
              e.target.style.border = "2px solid var(--border-focus)";
            }}
            onBlur={(e) => {
              e.target.style.border = errors.email
                ? "0.5px solid #8C1A1A"
                : "0.5px solid var(--border-strong)";
            }}
          />
          {errors.email && (
            <p className="mt-1 text-small" style={{ color: "#8C1A1A" }}>
              {errors.email.message}
            </p>
          )}
        </div>

        <div>
          <label
            className="block text-[13px] font-medium mb-[6px]"
            style={{ color: "var(--text-primary)" }}
            htmlFor="password"
          >
            Password
          </label>
          <input
            id="password"
            type="password"
            autoComplete="current-password"
            placeholder="••••••••"
            {...register("password")}
            className="w-full rounded-md px-3 text-body outline-none transition-all"
            style={{
              height: "36px",
              background: "var(--bg-surface)",
              border: errors.password
                ? "0.5px solid #8C1A1A"
                : "0.5px solid var(--border-strong)",
              color: "var(--text-primary)",
            }}
            onFocus={(e) => {
              e.target.style.border = "2px solid var(--border-focus)";
            }}
            onBlur={(e) => {
              e.target.style.border = errors.password
                ? "0.5px solid #8C1A1A"
                : "0.5px solid var(--border-strong)";
            }}
          />
          {errors.password && (
            <p className="mt-1 text-small" style={{ color: "#8C1A1A" }}>
              {errors.password.message}
            </p>
          )}
        </div>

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
            background: isSubmitting ? "#1B2A4A99" : "#1B2A4A",
            opacity: isSubmitting ? 0.6 : 1,
          }}
          onMouseEnter={(e) => {
            if (!isSubmitting) (e.target as HTMLButtonElement).style.background = "#0F1E38";
          }}
          onMouseLeave={(e) => {
            if (!isSubmitting) (e.target as HTMLButtonElement).style.background = "#1B2A4A";
          }}
        >
          {isSubmitting ? "Signing in…" : "Sign in"}
        </button>
      </form>

      <p className="mt-5 text-center text-small" style={{ color: "var(--text-muted)" }}>
        No account?{" "}
        <Link
          href="/register"
          className="font-medium"
          style={{ color: "var(--text-primary)" }}
        >
          Register
        </Link>
      </p>
    </div>
  );
}
