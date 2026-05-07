/**
 * Create assignment form — title, subject, description, total marks.
 */
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { assignmentsApi } from "@/lib/api";

const schema = z.object({
  title: z.string().min(1, "Title is required"),
  subject: z.string().min(1, "Subject is required"),
  description: z.string().optional(),
  total_marks: z.number().int().min(1, "Must be at least 1"),
});

type FormData = z.infer<typeof schema>;

function Field({
  label, error, children,
}: {
  label: string; error?: string; children: React.ReactNode;
}) {
  return (
    <div>
      <label
        className="block text-[13px] font-medium mb-[6px]"
        style={{ color: "var(--text-primary)" }}
      >
        {label}
      </label>
      {children}
      {error && (
        <p className="mt-1 text-small" style={{ color: "#8C1A1A" }}>
          {error}
        </p>
      )}
    </div>
  );
}

const inputStyle = {
  height: "36px",
  background: "var(--bg-surface)",
  border: "0.5px solid var(--border-strong)",
  color: "var(--text-primary)",
  borderRadius: "6px",
  padding: "0 12px",
  fontSize: "14px",
  width: "100%",
  outline: "none",
};

export default function NewAssignmentPage() {
  const router = useRouter();
  const qc = useQueryClient();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormData>({ resolver: zodResolver(schema) });

  const mutation = useMutation({
    mutationFn: (data: FormData) => assignmentsApi.create(data),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["assignments"] });
      router.push(`/assignments/${res.data.id}`);
    },
    onError: (err: unknown) => {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Failed to create assignment.";
      setServerError(msg);
    },
  });

  const onSubmit = (data: FormData) => {
    setServerError(null);
    mutation.mutate(data);
  };

  return (
    <div className="max-w-[560px]">
      {/* Back link */}
      <Link
        href="/assignments"
        className="mb-5 flex items-center gap-1.5 text-small transition-all"
        style={{ color: "var(--text-muted)" }}
      >
        <ArrowLeft size={14} />
        Back to assignments
      </Link>

      <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
        New assignment
      </h1>
      <p className="mt-1 mb-6 text-small" style={{ color: "var(--text-muted)" }}>
        Fill in the details, then add questions and rubric criteria.
      </p>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        <Field label="Title" error={errors.title?.message}>
          <input
            type="text"
            placeholder="e.g. Chapter 3 Quiz"
            {...register("title")}
            style={inputStyle}
            onFocus={(e) => (e.target.style.border = "2px solid var(--border-focus)")}
            onBlur={(e) => (e.target.style.border = errors.title ? "0.5px solid #8C1A1A" : "0.5px solid var(--border-strong)")}
          />
        </Field>

        <Field label="Subject" error={errors.subject?.message}>
          <input
            type="text"
            placeholder="e.g. Mathematics"
            {...register("subject")}
            style={inputStyle}
            onFocus={(e) => (e.target.style.border = "2px solid var(--border-focus)")}
            onBlur={(e) => (e.target.style.border = errors.subject ? "0.5px solid #8C1A1A" : "0.5px solid var(--border-strong)")}
          />
        </Field>

        <Field label="Description (optional)" error={errors.description?.message}>
          <textarea
            rows={3}
            placeholder="Optional context for students or yourself"
            {...register("description")}
            className="w-full resize-none rounded-md px-3 py-2 text-body outline-none transition-all"
            style={{
              background: "var(--bg-surface)",
              border: "0.5px solid var(--border-strong)",
              color: "var(--text-primary)",
            }}
            onFocus={(e) => (e.target.style.border = "2px solid var(--border-focus)")}
            onBlur={(e) => (e.target.style.border = "0.5px solid var(--border-strong)")}
          />
        </Field>

        <Field label="Total marks" error={errors.total_marks?.message}>
          <input
            type="number"
            min={1}
            placeholder="e.g. 100"
            {...register("total_marks", { valueAsNumber: true })}
            style={{ ...inputStyle, width: "120px" }}
            onFocus={(e) => (e.target.style.border = "2px solid var(--border-focus)")}
            onBlur={(e) =>
              (e.target.style.border = errors.total_marks ? "0.5px solid #8C1A1A" : "0.5px solid var(--border-strong)")
            }
          />
        </Field>

        {serverError && (
          <p
            className="rounded-md px-3 py-2 text-small"
            style={{ background: "#FEF2F2", color: "#8C1A1A", border: "0.5px solid #FDDEDE" }}
          >
            {serverError}
          </p>
        )}

        <div className="flex gap-3 pt-2">
          <button
            type="submit"
            disabled={mutation.isPending}
            className="rounded-md px-4 text-body font-medium text-white transition-all"
            style={{
              height: "36px",
              background: "#1B2A4A",
              opacity: mutation.isPending ? 0.6 : 1,
            }}
            onMouseEnter={(e) => {
              if (!mutation.isPending) (e.currentTarget as HTMLElement).style.background = "#0F1E38";
            }}
            onMouseLeave={(e) => {
              if (!mutation.isPending) (e.currentTarget as HTMLElement).style.background = "#1B2A4A";
            }}
          >
            {mutation.isPending ? "Creating…" : "Create assignment"}
          </button>
          <Link
            href="/assignments"
            className="flex items-center rounded-md px-4 text-body font-medium transition-all"
            style={{
              height: "36px",
              border: "0.5px solid var(--border-strong)",
              color: "var(--text-primary)",
            }}
            onMouseEnter={(e) => ((e.currentTarget as HTMLElement).style.background = "var(--bg-hover)")}
            onMouseLeave={(e) => ((e.currentTarget as HTMLElement).style.background = "transparent")}
          >
            Cancel
          </Link>
        </div>
      </form>
    </div>
  );
}
