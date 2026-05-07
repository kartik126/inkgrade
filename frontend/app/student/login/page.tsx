/**
 * Student login — roll number + class code, no email/password.
 * Mobile-first card layout matches the teacher login styling.
 */
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { studentAuthApi } from "@/lib/api";
import { useStudentStore } from "@/store/student";

const schema = z.object({
  roll_number: z.string().min(1, "Roll number is required"),
  class_code: z.string().min(4, "Enter the class code from your teacher"),
});

type LoginForm = z.infer<typeof schema>;

export default function StudentLoginPage() {
  const router = useRouter();
  const params = useSearchParams();
  const setStudent = useStudentStore((s) => s.setStudent);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({ resolver: zodResolver(schema) });

  const onSubmit = async (data: LoginForm) => {
    setServerError(null);
    try {
      const res = await studentAuthApi.login({
        roll_number: data.roll_number.trim(),
        class_code: data.class_code.trim().toUpperCase(),
      });
      setStudent(res.data.student);
      router.push(params.get("next") ?? "/student");
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Login failed. Check your roll number and class code.";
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
      <div className="mb-6 flex items-center gap-2">
        <span className="h-2 w-2 rounded-full" style={{ background: "#1B2A4A" }} />
        <span className="text-sm font-bold tracking-[0.5px]" style={{ color: "#1B2A4A" }}>
          Grade<span style={{ color: "#1A7A55" }}>AI</span>
        </span>
      </div>

      <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
        Student sign in
      </h1>
      <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
        Use the class code your teacher gave you.
      </p>

      <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4" noValidate>
        <div>
          <label className="block text-[13px] font-medium mb-[6px]" style={{ color: "var(--text-primary)" }}>
            Roll number
          </label>
          <input
            type="text"
            inputMode="text"
            autoCapitalize="characters"
            className="w-full rounded-md px-3 py-2 text-body outline-none"
            style={{
              background: "var(--bg-surface)",
              border: "0.5px solid var(--border-default)",
              color: "var(--text-primary)",
            }}
            {...register("roll_number")}
          />
          {errors.roll_number && (
            <p className="mt-1 text-micro" style={{ color: "#8C1A1A" }}>
              {errors.roll_number.message}
            </p>
          )}
        </div>

        <div>
          <label className="block text-[13px] font-medium mb-[6px]" style={{ color: "var(--text-primary)" }}>
            Class code
          </label>
          <input
            type="text"
            autoCapitalize="characters"
            spellCheck={false}
            className="w-full rounded-md px-3 py-2 font-mono text-body outline-none uppercase tracking-[2px]"
            style={{
              background: "var(--bg-surface)",
              border: "0.5px solid var(--border-default)",
              color: "var(--text-primary)",
            }}
            {...register("class_code")}
          />
          {errors.class_code && (
            <p className="mt-1 text-micro" style={{ color: "#8C1A1A" }}>
              {errors.class_code.message}
            </p>
          )}
        </div>

        {serverError && (
          <div
            className="rounded-md px-3 py-2 text-small"
            style={{ background: "#FEF2F2", color: "#8C1A1A", border: "0.5px solid #FDDEDE" }}
          >
            {serverError}
          </div>
        )}

        <button
          type="submit"
          disabled={isSubmitting}
          className="w-full rounded-md py-2 text-small font-medium"
          style={{
            background: "#1B2A4A",
            color: "#FFFFFF",
            opacity: isSubmitting ? 0.6 : 1,
          }}
        >
          {isSubmitting ? "Signing in…" : "Sign in"}
        </button>
      </form>

      <p className="mt-6 text-micro" style={{ color: "var(--text-muted)" }}>
        Are you a teacher?{" "}
        <Link href="/login" style={{ color: "#1B2A4A", textDecoration: "underline" }}>
          Teacher sign in
        </Link>
      </p>
    </div>
  );
}
