/**
 * Submission review page — side-by-side image / transcribed text / AI grade.
 * Teacher can override per-question scores and finalize the submission.
 */
"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  AlertTriangle,
  CheckCircle,
  Edit3,
  Lock,
  Sparkles,
} from "lucide-react";

import {
  GradingResultDetail,
  SubmissionStatus,
  gradingApi,
} from "@/lib/api";

// ── Status pill ──────────────────────────────────────────────────────────────

const STATUS: Record<SubmissionStatus, { bg: string; text: string; border: string; label: string }> = {
  pending:       { bg: "#F8F9FB", text: "#9AA5B4", border: "#EEF1F5", label: "Pending" },
  processing:    { bg: "#EEF3FA", text: "#1B2A4A", border: "#D6E4F7", label: "Processing" },
  graded:        { bg: "#E8F6EE", text: "#1A6640", border: "#D1EFE1", label: "Graded" },
  review_needed: { bg: "#FFF4E0", text: "#9A5500", border: "#FDDCAA", label: "Review needed" },
};

function StatusBadge({ status }: { status: SubmissionStatus }) {
  const s = STATUS[status];
  return (
    <span
      className="inline-block rounded-sm px-[7px] py-[2px] text-micro uppercase tracking-[0.4px]"
      style={{ background: s.bg, color: s.text, border: `0.5px solid ${s.border}` }}
    >
      {s.label}
    </span>
  );
}

// ── Confidence pill ──────────────────────────────────────────────────────────

function ConfidencePill({ value }: { value: number }) {
  // <0.7 = warning, ≥0.7 = success
  const low = value < 0.7;
  return (
    <span
      className="inline-flex items-center gap-1 rounded-sm px-[6px] py-[1px] font-mono text-micro"
      style={{
        background: low ? "#FFF4E0" : "#E8F6EE",
        color: low ? "#9A5500" : "#1A6640",
        border: `0.5px solid ${low ? "#FDDCAA" : "#D1EFE1"}`,
      }}
    >
      {low && <AlertTriangle size={9} />}
      {(value * 100).toFixed(0)}%
    </span>
  );
}

// ── Override panel ───────────────────────────────────────────────────────────

function OverridePanel({
  result,
  onCancel,
  onSaved,
}: {
  result: GradingResultDetail;
  onCancel: () => void;
  onSaved: () => void;
}) {
  const qc = useQueryClient();
  const [score, setScore] = useState<string>(
    result.is_overridden && result.override_score != null
      ? String(result.override_score)
      : String(result.score)
  );
  const [reason, setReason] = useState<string>(result.override_reason ?? "");
  const [error, setError] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: () =>
      gradingApi.override(result.id, {
        override_score: Number(score),
        override_reason: reason,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["submission-grading", result.submission_id] });
      onSaved();
    },
    onError: (err: unknown) => {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Failed to save override.";
      setError(msg);
    },
  });

  const maxScore = Number(result.max_score);
  const numericScore = Number(score);
  const valid =
    !Number.isNaN(numericScore) &&
    numericScore >= 0 &&
    numericScore <= maxScore &&
    reason.trim().length > 0;

  return (
    <div
      className="mt-3 rounded-md p-3 space-y-2"
      style={{ background: "#F5F0FF", border: "0.5px solid #C4B5FD" }}
    >
      <div className="flex items-center gap-2">
        <Edit3 size={12} style={{ color: "#5B21B6" }} />
        <p className="text-micro uppercase tracking-[0.4px] font-semibold" style={{ color: "#5B21B6" }}>
          Override score
        </p>
      </div>

      <div className="flex items-center gap-2">
        <input
          type="number"
          min={0}
          max={maxScore}
          step="0.1"
          value={score}
          onChange={(e) => setScore(e.target.value)}
          className="rounded-md font-mono text-body outline-none"
          style={{
            height: "32px",
            width: "80px",
            padding: "0 8px",
            background: "var(--bg-surface)",
            border: "0.5px solid var(--border-strong)",
            color: "var(--text-primary)",
          }}
        />
        <span className="font-mono text-small" style={{ color: "var(--text-muted)" }}>
          / {maxScore}
        </span>
      </div>

      <textarea
        rows={2}
        placeholder="Reason for the override (visible to other reviewers)"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        className="w-full resize-none rounded-md px-3 py-2 text-small outline-none"
        style={{
          background: "var(--bg-surface)",
          border: "0.5px solid var(--border-strong)",
          color: "var(--text-primary)",
        }}
      />

      {error && (
        <p className="text-small" style={{ color: "#8C1A1A" }}>{error}</p>
      )}

      <div className="flex gap-2">
        <button
          onClick={() => mutation.mutate()}
          disabled={!valid || mutation.isPending}
          className="rounded-md px-3 text-small font-medium text-white transition-all"
          style={{
            height: "30px",
            background: "#5B21B6",
            opacity: !valid || mutation.isPending ? 0.5 : 1,
          }}
        >
          {mutation.isPending ? "Saving…" : result.is_overridden ? "Update override" : "Save override"}
        </button>
        <button
          onClick={onCancel}
          className="rounded-md px-3 text-small font-medium transition-all"
          style={{
            height: "30px",
            border: "0.5px solid var(--border-strong)",
            color: "var(--text-primary)",
          }}
        >
          Cancel
        </button>
      </div>
    </div>
  );
}

// ── Per-question grade card ──────────────────────────────────────────────────

function GradeCard({ result, locked }: { result: GradingResultDetail; locked: boolean }) {
  const [editing, setEditing] = useState(false);

  const aiScore = Number(result.score);
  const overrideScore = result.override_score != null ? Number(result.override_score) : null;
  const effective = Number(result.effective_score);
  const maxScore = Number(result.max_score);
  const aiConfidence = Number(result.confidence);
  const htrConfidence = result.htr_confidence != null ? Number(result.htr_confidence) : null;

  const overridden = result.is_overridden;

  return (
    <div
      className="rounded-lg overflow-hidden"
      style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
    >
      {/* Header */}
      <div
        className="flex items-start gap-3 px-4 py-3"
        style={{ borderBottom: "0.5px solid var(--border-default)" }}
      >
        <span
          className="font-mono text-micro shrink-0 mt-1"
          style={{ color: "var(--text-muted)", width: "20px" }}
        >
          Q{result.question_number}
        </span>
        <p className="flex-1 text-body font-medium" style={{ color: "var(--text-primary)" }}>
          {result.question_text}
        </p>
        <div className="flex flex-col items-end gap-1 shrink-0">
          <div className="flex items-baseline gap-1">
            <span
              className="font-mono text-h2 font-semibold"
              style={{ color: overridden ? "#5B21B6" : "var(--text-primary)" }}
            >
              {effective}
            </span>
            <span className="font-mono text-small" style={{ color: "var(--text-muted)" }}>
              / {maxScore}
            </span>
          </div>
          {overridden && (
            <span
              className="font-mono text-micro line-through"
              style={{ color: "var(--text-muted)" }}
              title="Original AI score"
            >
              AI: {aiScore}
            </span>
          )}
        </div>
      </div>

      {/* Body */}
      <div className="px-4 py-3 space-y-3">
        {/* Confidence row */}
        <div className="flex items-center gap-3 text-small">
          <span className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
            AI confidence
          </span>
          <ConfidencePill value={aiConfidence} />
          {htrConfidence != null && (
            <>
              <span className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
                HTR
              </span>
              <ConfidencePill value={htrConfidence} />
            </>
          )}
          {result.flags.length > 0 && (
            <div className="flex flex-wrap gap-1">
              {result.flags.map((flag) => (
                <span
                  key={flag}
                  className="rounded-sm px-[6px] py-[1px] text-micro uppercase tracking-[0.4px]"
                  style={{
                    background: "#FFF4E0",
                    color: "#9A5500",
                    border: "0.5px solid #FDDCAA",
                  }}
                >
                  {flag.replace(/_/g, " ")}
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Transcribed text */}
        {result.transcribed_text != null && (
          <div>
            <p className="text-micro uppercase tracking-[0.4px] mb-1" style={{ color: "var(--text-muted)" }}>
              Transcribed answer
            </p>
            <p
              className="rounded-md px-3 py-2 text-small whitespace-pre-wrap"
              style={{
                background: "var(--bg-subtle)",
                border: "0.5px solid var(--border-default)",
                color: "var(--text-secondary)",
                fontFamily: "var(--font-mono, JetBrains Mono, monospace)",
              }}
            >
              {result.transcribed_text || "(empty)"}
            </p>
          </div>
        )}

        {/* Rubric criteria + partial credit */}
        <div>
          <p className="text-micro uppercase tracking-[0.4px] mb-2" style={{ color: "var(--text-muted)" }}>
            Rubric breakdown
          </p>
          <div className="space-y-1">
            {result.partial_credit_breakdown.length === 0 ? (
              <p className="text-small" style={{ color: "var(--text-muted)" }}>
                No per-criterion breakdown.
              </p>
            ) : (
              result.partial_credit_breakdown.map((c, i) => (
                <div
                  key={i}
                  className="flex items-start justify-between gap-3 rounded-md px-3 py-2"
                  style={{ background: "var(--bg-subtle)" }}
                >
                  <div className="flex-1">
                    <p className="text-small font-medium" style={{ color: "var(--text-primary)" }}>
                      {c.criterion}
                    </p>
                    <p className="mt-0.5 text-small" style={{ color: "var(--text-muted)" }}>
                      {c.reason}
                    </p>
                  </div>
                  <span
                    className="font-mono text-small font-semibold shrink-0"
                    style={{ color: "var(--text-primary)" }}
                  >
                    {c.points_awarded} / {c.points_possible}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>

        {/* AI feedback + reasoning */}
        <div>
          <p className="text-micro uppercase tracking-[0.4px] mb-1" style={{ color: "var(--text-muted)" }}>
            Student feedback
          </p>
          <p className="text-small" style={{ color: "var(--text-secondary)" }}>
            {result.ai_feedback}
          </p>
        </div>
        <div>
          <p className="text-micro uppercase tracking-[0.4px] mb-1" style={{ color: "var(--text-muted)" }}>
            AI reasoning
          </p>
          <p className="text-small italic" style={{ color: "var(--text-muted)" }}>
            {result.ai_reasoning}
          </p>
        </div>

        {/* Existing override banner */}
        {overridden && !editing && (
          <div
            className="rounded-md px-3 py-2"
            style={{ background: "#F5F0FF", border: "0.5px solid #C4B5FD" }}
          >
            <p className="text-micro uppercase tracking-[0.4px] mb-1" style={{ color: "#5B21B6" }}>
              Teacher override
            </p>
            <p className="text-small" style={{ color: "var(--text-secondary)" }}>
              <span className="font-mono" style={{ color: "#5B21B6" }}>
                {overrideScore} / {maxScore}
              </span>{" "}
              — {result.override_reason}
            </p>
          </div>
        )}

        {/* Override editor / trigger */}
        {!locked && (
          editing ? (
            <OverridePanel
              result={result}
              onCancel={() => setEditing(false)}
              onSaved={() => setEditing(false)}
            />
          ) : (
            <button
              onClick={() => setEditing(true)}
              className="flex items-center gap-1.5 text-small transition-all"
              style={{ color: "#5B21B6" }}
            >
              <Edit3 size={12} />
              {overridden ? "Edit override" : "Override score"}
            </button>
          )
        )}
      </div>
    </div>
  );
}

// ── Page ─────────────────────────────────────────────────────────────────────

export default function SubmissionReviewPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const qc = useQueryClient();
  const [showFinalizeConfirm, setShowFinalizeConfirm] = useState(false);

  const { data, isLoading, isError } = useQuery({
    queryKey: ["submission-grading", id],
    queryFn: () => gradingApi.getSubmission(id).then((r) => r.data),
  });

  const finalizeMutation = useMutation({
    mutationFn: () => gradingApi.finalize(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["submission-grading", id] });
      setShowFinalizeConfirm(false);
    },
  });

  if (isLoading) {
    return <div className="text-small" style={{ color: "var(--text-muted)" }}>Loading…</div>;
  }
  if (isError || !data) {
    return <div className="text-small" style={{ color: "#8C1A1A" }}>Submission not found.</div>;
  }

  const finalized = data.finalized_at != null;
  const total = data.total_score != null ? Number(data.total_score) : null;
  const overrideCount = data.results.filter((r) => r.is_overridden).length;

  return (
    <div className="max-w-[1200px]">
      <Link
        href={`/assignments/${data.assignment_id}`}
        className="mb-5 flex items-center gap-1.5 text-small"
        style={{ color: "var(--text-muted)" }}
      >
        <ArrowLeft size={14} /> Back to assignment
      </Link>

      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
              {data.student_name}
            </h1>
            <StatusBadge status={data.status} />
            {finalized && (
              <span
                className="inline-flex items-center gap-1 rounded-sm px-[7px] py-[2px] text-micro uppercase tracking-[0.4px]"
                style={{ background: "#E8F6EE", color: "#1A6640", border: "0.5px solid #D1EFE1" }}
              >
                <Lock size={10} /> Finalized
              </span>
            )}
          </div>
          <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
            Roll {data.student_roll_number} — {data.assignment_title}
          </p>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          <div className="text-right">
            <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
              Total
            </p>
            <p className="font-mono text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
              {total ?? "—"}
              <span className="text-body font-normal" style={{ color: "var(--text-muted)" }}>
                {" "}/ {data.total_marks}
              </span>
            </p>
          </div>

          {!finalized && (
            <button
              onClick={() => setShowFinalizeConfirm(true)}
              disabled={data.results.length === 0}
              className="flex items-center gap-2 rounded-md px-4 text-body font-medium text-white transition-all"
              style={{
                height: "36px",
                background: "#1A7A55",
                opacity: data.results.length === 0 ? 0.5 : 1,
              }}
            >
              <CheckCircle size={14} />
              Finalize
            </button>
          )}
        </div>
      </div>

      {/* Override summary */}
      {overrideCount > 0 && (
        <div
          className="mt-4 flex items-center gap-2 rounded-md px-3 py-2"
          style={{ background: "#F5F0FF", border: "0.5px solid #C4B5FD" }}
        >
          <Edit3 size={12} style={{ color: "#5B21B6" }} />
          <p className="text-small" style={{ color: "#5B21B6" }}>
            {overrideCount} {overrideCount === 1 ? "override" : "overrides"} applied — total score reflects effective scores.
          </p>
        </div>
      )}

      {/* Finalize confirm dialog */}
      {showFinalizeConfirm && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center"
          style={{ background: "rgba(15,30,56,0.4)" }}
          onClick={() => setShowFinalizeConfirm(false)}
        >
          <div
            className="rounded-lg p-5 max-w-[420px]"
            style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
            onClick={(e) => e.stopPropagation()}
          >
            <p className="text-h2 font-semibold mb-2" style={{ color: "var(--text-primary)" }}>
              Finalize submission?
            </p>
            <p className="text-small mb-4" style={{ color: "var(--text-secondary)" }}>
              The submission will be locked. You can still view it, but no further edits or
              overrides will be possible.
            </p>
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setShowFinalizeConfirm(false)}
                className="rounded-md px-3 text-small font-medium"
                style={{
                  height: "32px",
                  border: "0.5px solid var(--border-strong)",
                  color: "var(--text-primary)",
                }}
              >
                Cancel
              </button>
              <button
                onClick={() => finalizeMutation.mutate()}
                disabled={finalizeMutation.isPending}
                className="rounded-md px-3 text-small font-medium text-white"
                style={{
                  height: "32px",
                  background: "#1A7A55",
                  opacity: finalizeMutation.isPending ? 0.6 : 1,
                }}
              >
                {finalizeMutation.isPending ? "Finalizing…" : "Yes, finalize"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Two-column layout: pages | grades */}
      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(280px,_360px)_1fr]">
        {/* Page images */}
        <div>
          <p
            className="mb-2 text-h3 uppercase tracking-[0.5px] font-semibold"
            style={{ color: "var(--text-secondary)" }}
          >
            Submission pages ({data.page_image_paths.length})
          </p>
          <div className="space-y-3">
            {data.page_image_paths.length === 0 && (
              <p className="text-small" style={{ color: "var(--text-muted)" }}>
                No pages uploaded.
              </p>
            )}
            {data.page_image_paths.map((path, idx) => (
              <div
                key={idx}
                className="rounded-md overflow-hidden"
                style={{ background: "var(--bg-subtle)", border: "0.5px solid var(--border-default)" }}
              >
                <div
                  className="flex items-center justify-between px-3 py-2"
                  style={{ borderBottom: "0.5px solid var(--border-default)" }}
                >
                  <span className="font-mono text-micro" style={{ color: "var(--text-muted)" }}>
                    Page {idx + 1}
                  </span>
                  <span className="font-mono text-micro truncate ml-2" style={{ color: "var(--text-muted)", maxWidth: 200 }}>
                    {path.split("/").pop()}
                  </span>
                </div>
                <p
                  className="px-3 py-3 text-small"
                  style={{ color: "var(--text-muted)" }}
                >
                  Image preview not available — backend file streaming endpoint pending.
                </p>
              </div>
            ))}
          </div>

          {data.student_feedback && (
            <div className="mt-6">
              <p
                className="mb-2 text-h3 uppercase tracking-[0.5px] font-semibold"
                style={{ color: "var(--text-secondary)" }}
              >
                Student feedback
              </p>
              <div
                className="rounded-md p-3 space-y-3"
                style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
              >
                <p className="text-small" style={{ color: "var(--text-secondary)" }}>
                  {data.student_feedback.overall_comment}
                </p>
                {data.student_feedback.strengths.length > 0 && (
                  <div>
                    <p className="text-micro uppercase tracking-[0.4px] mb-1" style={{ color: "#1A6640" }}>
                      Strengths
                    </p>
                    <ul className="space-y-0.5 list-disc pl-4">
                      {data.student_feedback.strengths.map((s, i) => (
                        <li key={i} className="text-small" style={{ color: "var(--text-secondary)" }}>{s}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {data.student_feedback.areas_for_improvement.length > 0 && (
                  <div>
                    <p className="text-micro uppercase tracking-[0.4px] mb-1" style={{ color: "#9A5500" }}>
                      Areas to improve
                    </p>
                    <ul className="space-y-0.5 list-disc pl-4">
                      {data.student_feedback.areas_for_improvement.map((s, i) => (
                        <li key={i} className="text-small" style={{ color: "var(--text-secondary)" }}>{s}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {data.student_feedback.suggested_topics.length > 0 && (
                  <div>
                    <p className="text-micro uppercase tracking-[0.4px] mb-1" style={{ color: "var(--text-muted)" }}>
                      Suggested topics
                    </p>
                    <div className="flex flex-wrap gap-1">
                      {data.student_feedback.suggested_topics.map((t, i) => (
                        <span
                          key={i}
                          className="rounded-sm px-[6px] py-[1px] text-micro"
                          style={{
                            background: "var(--bg-subtle)",
                            color: "var(--text-secondary)",
                            border: "0.5px solid var(--border-default)",
                          }}
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Grade cards */}
        <div>
          <p
            className="mb-2 text-h3 uppercase tracking-[0.5px] font-semibold flex items-center gap-2"
            style={{ color: "var(--text-secondary)" }}
          >
            <Sparkles size={12} /> Grading ({data.results.length})
          </p>

          {data.results.length === 0 ? (
            <div
              className="flex items-center justify-center rounded-lg py-10"
              style={{ background: "var(--bg-subtle)", border: "0.5px dashed var(--border-strong)" }}
            >
              <p className="text-small" style={{ color: "var(--text-muted)" }}>
                Grading hasn&apos;t completed yet for this submission.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {data.results.map((r) => (
                <GradeCard key={r.id} result={r} locked={finalized} />
              ))}
            </div>
          )}
        </div>
      </div>

      {finalizeMutation.isError && (
        <p className="mt-4 text-small" style={{ color: "#8C1A1A" }}>
          Failed to finalize. Please try again.
        </p>
      )}
    </div>
  );
}
