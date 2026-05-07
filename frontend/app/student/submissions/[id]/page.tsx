/**
 * Student-facing submission detail — score per question, feedback, and a flag
 * button on each result so the student can ask the teacher to re-review.
 */
"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Flag } from "lucide-react";

import { studentPortalApi, type StudentQuestionResult } from "@/lib/api";

export default function StudentSubmissionDetailPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();

  const { data, isLoading, isError } = useQuery({
    queryKey: ["student-submission", id],
    queryFn: () => studentPortalApi.getSubmission(id).then((r) => r.data),
  });

  const [flagFor, setFlagFor] = useState<StudentQuestionResult | null>(null);
  const [reason, setReason] = useState("");
  const [flagError, setFlagError] = useState<string | null>(null);

  const flagMutation = useMutation({
    mutationFn: () =>
      studentPortalApi.flagSubmission(id, {
        grading_result_id: flagFor?.grading_result_id,
        reason: reason.trim(),
      }),
    onSuccess: () => {
      setFlagFor(null);
      setReason("");
      setFlagError(null);
      qc.invalidateQueries({ queryKey: ["student-submission", id] });
    },
    onError: (err: unknown) => {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Could not raise the flag. Try again.";
      setFlagError(msg);
    },
  });

  if (isLoading) {
    return (
      <p className="text-small" style={{ color: "var(--text-muted)" }}>
        Loading…
      </p>
    );
  }
  if (isError || !data) {
    return (
      <p className="text-small" style={{ color: "#8C1A1A" }}>
        Could not load this submission.
      </p>
    );
  }

  const pct =
    data.total_score != null
      ? Math.round((Number(data.total_score) / data.total_marks) * 100)
      : null;

  return (
    <div>
      <Link
        href="/student"
        className="mb-4 flex items-center gap-1.5 text-small"
        style={{ color: "var(--text-muted)" }}
      >
        <ArrowLeft size={14} /> Back
      </Link>

      {/* Header card */}
      <div
        className="rounded-lg p-4"
        style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
      >
        <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
          {data.subject}
        </p>
        <h1 className="mt-1 text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
          {data.assignment_title}
        </h1>
        <div className="mt-4 flex items-end gap-4">
          <div>
            <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
              Total
            </p>
            <p className="font-mono text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
              {data.total_score ?? "—"}
              <span className="text-body font-normal" style={{ color: "var(--text-muted)" }}>
                /{data.total_marks}
              </span>
            </p>
          </div>
          {pct != null && (
            <div className="ml-auto text-right">
              <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
                Percentage
              </p>
              <p className="font-mono text-h2 font-bold" style={{ color: "#1A6640" }}>
                {pct}%
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Per-question results */}
      <p
        className="mt-6 mb-2 text-h3 uppercase tracking-[0.5px] font-semibold"
        style={{ color: "var(--text-secondary)" }}
      >
        Questions
      </p>
      <div className="space-y-2">
        {data.questions.map((q) => (
          <div
            key={q.grading_result_id}
            className="rounded-lg p-4"
            style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0 flex-1">
                <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
                  Question {q.question_number}
                </p>
                <p className="mt-1 text-body" style={{ color: "var(--text-primary)" }}>
                  {q.question_text}
                </p>
              </div>
              <p className="font-mono text-body font-bold" style={{ color: "var(--text-primary)" }}>
                {q.score}
                <span className="font-normal" style={{ color: "var(--text-muted)" }}>
                  /{q.max_score}
                </span>
              </p>
            </div>

            {q.is_overridden && (
              <p
                className="mt-2 inline-block rounded-md px-2 py-0.5 text-micro uppercase tracking-[0.4px]"
                style={{ background: "#F5F0FF", color: "#5B21B6", border: "0.5px solid #C4B5FD" }}
              >
                Adjusted by teacher
              </p>
            )}

            {q.feedback && (
              <p className="mt-3 text-small" style={{ color: "var(--text-secondary)" }}>
                {q.feedback}
              </p>
            )}

            {q.partial_credit.length > 0 && (
              <ul className="mt-3 space-y-1.5">
                {q.partial_credit.map((c, i) => (
                  <li key={i} className="text-micro" style={{ color: "var(--text-muted)" }}>
                    <span className="font-medium" style={{ color: "var(--text-secondary)" }}>
                      {c.criterion}:
                    </span>{" "}
                    {c.points_awarded}/{c.points_possible}
                    {c.reason ? ` — ${c.reason}` : ""}
                  </li>
                ))}
              </ul>
            )}

            <div className="mt-3 flex justify-end">
              {q.student_flag_open ? (
                <span
                  className="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-micro uppercase tracking-[0.4px]"
                  style={{ background: "#FFF4E0", color: "#9A5500", border: "0.5px solid #FDDCAA" }}
                >
                  <Flag size={12} /> Flag pending
                </span>
              ) : (
                <button
                  type="button"
                  onClick={() => {
                    setFlagFor(q);
                    setReason("");
                    setFlagError(null);
                  }}
                  disabled={data.finalized_at != null}
                  className="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-micro uppercase tracking-[0.4px]"
                  style={{
                    background: "var(--bg-surface)",
                    color: "var(--text-muted)",
                    border: "0.5px solid var(--border-default)",
                    opacity: data.finalized_at != null ? 0.5 : 1,
                  }}
                >
                  <Flag size={12} /> Flag for review
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Feedback block */}
      {data.feedback && (
        <>
          <p
            className="mt-6 mb-2 text-h3 uppercase tracking-[0.5px] font-semibold"
            style={{ color: "var(--text-secondary)" }}
          >
            Feedback
          </p>
          <div
            className="rounded-lg p-4"
            style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
          >
            <p className="text-body" style={{ color: "var(--text-primary)" }}>
              {data.feedback.overall_comment}
            </p>

            {data.feedback.strengths.length > 0 && (
              <div className="mt-4">
                <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "#1A6640" }}>
                  Strengths
                </p>
                <ul className="mt-1 list-disc pl-5">
                  {data.feedback.strengths.map((s, i) => (
                    <li key={i} className="text-small" style={{ color: "var(--text-secondary)" }}>
                      {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {data.feedback.areas_for_improvement.length > 0 && (
              <div className="mt-4">
                <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "#9A5500" }}>
                  Areas to improve
                </p>
                <ul className="mt-1 list-disc pl-5">
                  {data.feedback.areas_for_improvement.map((s, i) => (
                    <li key={i} className="text-small" style={{ color: "var(--text-secondary)" }}>
                      {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {data.feedback.suggested_topics.length > 0 && (
              <div className="mt-4">
                <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
                  Topics to revise
                </p>
                <ul className="mt-1 list-disc pl-5">
                  {data.feedback.suggested_topics.map((s, i) => (
                    <li key={i} className="text-small" style={{ color: "var(--text-secondary)" }}>
                      {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </>
      )}

      {/* Flag dialog (mobile sheet style) */}
      {flagFor && (
        <div
          className="fixed inset-0 z-20 flex items-end sm:items-center justify-center bg-black/30 px-4"
          onClick={() => setFlagFor(null)}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-sm rounded-lg p-5"
            style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
          >
            <p className="text-h2 font-bold" style={{ color: "var(--text-primary)" }}>
              Flag question {flagFor.question_number}
            </p>
            <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
              Tell your teacher why this grade should be reviewed.
            </p>
            <textarea
              rows={4}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="e.g. I think my working was correct…"
              className="mt-3 w-full rounded-md px-3 py-2 text-small outline-none"
              style={{
                background: "var(--bg-surface)",
                border: "0.5px solid var(--border-default)",
                color: "var(--text-primary)",
              }}
            />
            {flagError && (
              <p className="mt-2 text-micro" style={{ color: "#8C1A1A" }}>
                {flagError}
              </p>
            )}
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setFlagFor(null)}
                className="rounded-md px-3 py-1.5 text-small"
                style={{
                  background: "var(--bg-surface)",
                  color: "var(--text-muted)",
                  border: "0.5px solid var(--border-default)",
                }}
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={flagMutation.isPending || reason.trim().length < 4}
                onClick={() => flagMutation.mutate()}
                className="rounded-md px-3 py-1.5 text-small font-medium"
                style={{
                  background: "#1B2A4A",
                  color: "#FFFFFF",
                  opacity: flagMutation.isPending || reason.trim().length < 4 ? 0.6 : 1,
                }}
              >
                {flagMutation.isPending ? "Submitting…" : "Submit flag"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
