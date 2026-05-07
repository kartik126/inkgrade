/**
 * Assignment detail page — shows questions + rubric builder, publish flow.
 */
"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm, useFieldArray } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowLeft, Plus, Trash2, CheckCircle, ChevronDown, ChevronUp, Upload, UserPlus, ClipboardCheck, ArrowRight, BarChart3 } from "lucide-react";
import Link from "next/link";
import { assignmentsApi, studentsApi, Question, AssignmentStatus, SubmissionListItem, SubmissionStatus } from "@/lib/api";

// ── Status badge ──────────────────────────────────────────────────────────────

const STATUS_STYLES: Record<AssignmentStatus, { bg: string; text: string; border: string; label: string }> = {
  draft:  { bg: "#F8F9FB", text: "#9AA5B4", border: "#EEF1F5", label: "Draft" },
  active: { bg: "#E8F6EE", text: "#1A6640", border: "#D1EFE1", label: "Active" },
  closed: { bg: "#FEF2F2", text: "#8C1A1A", border: "#FDDEDE", label: "Closed" },
};

function StatusBadge({ status }: { status: AssignmentStatus }) {
  const s = STATUS_STYLES[status];
  return (
    <span
      className="inline-block rounded-sm px-[7px] py-[2px] text-micro uppercase tracking-[0.4px]"
      style={{ background: s.bg, color: s.text, border: `0.5px solid ${s.border}` }}
    >
      {s.label}
    </span>
  );
}

// ── Add question form ─────────────────────────────────────────────────────────

const criterionSchema = z.object({
  criterion_text: z.string().min(1, "Required"),
  points: z.number().int().min(1, "Min 1"),
  description: z.string().optional(),
});

const questionSchema = z.object({
  question_text: z.string().min(1, "Question text is required"),
  max_score: z.number().int().min(1, "Min 1"),
  criteria: z.array(criterionSchema).min(1, "Add at least one criterion"),
}).superRefine((val, ctx) => {
  const total = val.criteria.reduce((s, c) => s + (Number(c.points) || 0), 0);
  if (total !== Number(val.max_score)) {
    ctx.addIssue({
      code: z.ZodIssueCode.custom,
      path: ["criteria"],
      message: `Criteria total (${total}) must equal max score (${val.max_score})`,
    });
  }
});

type QuestionFormData = z.infer<typeof questionSchema>;

const inputStyle = (error?: boolean): React.CSSProperties => ({
  height: "32px",
  background: "var(--bg-surface)",
  border: `0.5px solid ${error ? "#8C1A1A" : "var(--border-strong)"}`,
  color: "var(--text-primary)",
  borderRadius: "6px",
  padding: "0 10px",
  fontSize: "14px",
  outline: "none",
  width: "100%",
});

function AddQuestionForm({
  assignmentId,
  questionCount,
  onDone,
}: {
  assignmentId: string;
  questionCount: number;
  onDone: () => void;
}) {
  const qc = useQueryClient();
  const { register, control, handleSubmit, watch, formState: { errors }, reset } =
    useForm<QuestionFormData>({
      resolver: zodResolver(questionSchema),
      defaultValues: {
        question_text: "",
        max_score: 10,
        criteria: [{ criterion_text: "", points: 10, description: "" }],
      },
    });

  const { fields, append, remove } = useFieldArray({ control, name: "criteria" });
  const criteria = watch("criteria");
  const maxScore = watch("max_score");
  const criteriaTotal = criteria.reduce((s, c) => s + (Number(c.points) || 0), 0);

  const mutation = useMutation({
    mutationFn: (data: QuestionFormData) =>
      assignmentsApi.addQuestion(assignmentId, {
        question_number: questionCount + 1,
        order_index: questionCount,
        question_text: data.question_text,
        max_score: data.max_score,
        criteria: data.criteria.map((c) => ({
          criterion_text: c.criterion_text,
          points: c.points,
          description: c.description || undefined,
        })),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["assignment", assignmentId] });
      reset();
      onDone();
    },
  });

  return (
    <form
      onSubmit={handleSubmit((d) => mutation.mutate(d))}
      className="rounded-lg p-4 space-y-3"
      style={{ background: "var(--bg-subtle)", border: "0.5px solid var(--border-default)" }}
      noValidate
    >
      <p className="text-h3 uppercase tracking-[0.5px] font-semibold" style={{ color: "var(--text-secondary)" }}>
        New question
      </p>

      {/* Question text */}
      <div>
        <label className="block text-[13px] font-medium mb-[5px]" style={{ color: "var(--text-primary)" }}>
          Question
        </label>
        <textarea
          rows={2}
          placeholder="Enter the question text"
          {...register("question_text")}
          className="w-full resize-none rounded-md px-3 py-2 text-body outline-none transition-all"
          style={{
            background: "var(--bg-surface)",
            border: `0.5px solid ${errors.question_text ? "#8C1A1A" : "var(--border-strong)"}`,
            color: "var(--text-primary)",
          }}
        />
        {errors.question_text && (
          <p className="mt-1 text-small" style={{ color: "#8C1A1A" }}>{errors.question_text.message}</p>
        )}
      </div>

      {/* Max score */}
      <div>
        <label className="block text-[13px] font-medium mb-[5px]" style={{ color: "var(--text-primary)" }}>
          Max score
        </label>
        <input
          type="number"
          min={1}
          {...register("max_score", { valueAsNumber: true })}
          style={{ ...inputStyle(!!errors.max_score), width: "100px" }}
        />
        {errors.max_score && (
          <p className="mt-1 text-small" style={{ color: "#8C1A1A" }}>{errors.max_score.message}</p>
        )}
      </div>

      {/* Rubric criteria */}
      <div>
        <div className="flex items-center justify-between mb-2">
          <label className="text-[13px] font-medium" style={{ color: "var(--text-primary)" }}>
            Rubric criteria
          </label>
          <span
            className="text-small font-mono"
            style={{ color: criteriaTotal === Number(maxScore) ? "#1A6640" : "#9A5500" }}
          >
            {criteriaTotal} / {maxScore} pts
          </span>
        </div>

        <div className="space-y-2">
          {fields.map((field, idx) => (
            <div key={field.id} className="flex gap-2 items-start">
              <input
                type="text"
                placeholder="Criterion description"
                {...register(`criteria.${idx}.criterion_text`)}
                style={{ ...inputStyle(!!errors.criteria?.[idx]?.criterion_text), flex: 1 }}
              />
              <input
                type="number"
                min={1}
                placeholder="pts"
                {...register(`criteria.${idx}.points`, { valueAsNumber: true })}
                style={{ ...inputStyle(!!errors.criteria?.[idx]?.points), width: "64px" }}
              />
              {fields.length > 1 && (
                <button
                  type="button"
                  onClick={() => remove(idx)}
                  style={{ color: "var(--text-muted)", marginTop: "6px", flexShrink: 0 }}
                >
                  <Trash2 size={14} />
                </button>
              )}
            </div>
          ))}
        </div>

        {typeof errors.criteria === "object" && "message" in errors.criteria && (
          <p className="mt-1 text-small" style={{ color: "#8C1A1A" }}>
            {(errors.criteria as { message?: string }).message}
          </p>
        )}

        <button
          type="button"
          onClick={() => append({ criterion_text: "", points: 1, description: "" })}
          className="mt-2 flex items-center gap-1 text-small transition-all"
          style={{ color: "var(--text-muted)" }}
        >
          <Plus size={12} /> Add criterion
        </button>
      </div>

      {/* Actions */}
      <div className="flex gap-2 pt-1">
        <button
          type="submit"
          disabled={mutation.isPending}
          className="rounded-md px-3 text-small font-medium text-white transition-all"
          style={{ height: "32px", background: "#1B2A4A", opacity: mutation.isPending ? 0.6 : 1 }}
        >
          {mutation.isPending ? "Saving…" : "Add question"}
        </button>
        <button
          type="button"
          onClick={onDone}
          className="rounded-md px-3 text-small font-medium transition-all"
          style={{ height: "32px", border: "0.5px solid var(--border-strong)", color: "var(--text-primary)" }}
        >
          Cancel
        </button>
      </div>
    </form>
  );
}

// ── Question card ─────────────────────────────────────────────────────────────

function QuestionCard({
  question,
  assignmentId,
  isDraft,
}: {
  question: Question;
  assignmentId: string;
  isDraft: boolean;
}) {
  const [expanded, setExpanded] = useState(false);
  const qc = useQueryClient();

  const deleteMutation = useMutation({
    mutationFn: () => assignmentsApi.deleteQuestion(question.id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["assignment", assignmentId] }),
  });

  return (
    <div
      className="rounded-lg overflow-hidden"
      style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
    >
      <div
        className="flex items-center gap-3 px-4 py-3 cursor-pointer"
        style={{ borderBottom: expanded ? "0.5px solid var(--border-default)" : undefined }}
        onClick={() => setExpanded((v) => !v)}
      >
        <span
          className="font-mono text-micro shrink-0"
          style={{ color: "var(--text-muted)", width: "20px" }}
        >
          Q{question.question_number}
        </span>
        <span className="flex-1 text-body font-medium" style={{ color: "var(--text-primary)" }}>
          {question.question_text}
        </span>
        <span className="font-mono text-body font-semibold" style={{ color: "#1B2A4A" }}>
          {question.max_score} pts
        </span>
        {isDraft && (
          <button
            onClick={(e) => { e.stopPropagation(); deleteMutation.mutate(); }}
            className="ml-2 transition-all"
            style={{ color: "var(--text-muted)" }}
            title="Delete question"
          >
            <Trash2 size={14} />
          </button>
        )}
        {expanded ? <ChevronUp size={14} style={{ color: "var(--text-muted)" }} /> : <ChevronDown size={14} style={{ color: "var(--text-muted)" }} />}
      </div>

      {expanded && (
        <div className="px-4 py-3 space-y-1">
          <p className="text-micro uppercase tracking-[0.4px] mb-2" style={{ color: "var(--text-muted)" }}>
            Rubric criteria
          </p>
          {question.criteria.map((c) => (
            <div key={c.id} className="flex items-start justify-between gap-3">
              <span className="text-body" style={{ color: "var(--text-secondary)" }}>
                {c.criterion_text}
                {c.description && (
                  <span className="ml-1 text-small" style={{ color: "var(--text-muted)" }}>
                    — {c.description}
                  </span>
                )}
              </span>
              <span className="font-mono text-small font-semibold shrink-0" style={{ color: "var(--text-primary)" }}>
                {c.points} pts
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────

// ── Submission status badge ────────────────────────────────────────────────────

const SUB_STATUS: Record<SubmissionStatus, { bg: string; text: string; border: string; label: string }> = {
  pending:       { bg: "#F8F9FB", text: "#9AA5B4", border: "#EEF1F5", label: "Pending" },
  processing:    { bg: "#EEF3FA", text: "#1B2A4A", border: "#D6E4F7", label: "Processing" },
  graded:        { bg: "#E8F6EE", text: "#1A6640", border: "#D1EFE1", label: "Graded" },
  review_needed: { bg: "#FFF4E0", text: "#9A5500", border: "#FDDCAA", label: "Review needed" },
};

function SubStatusBadge({ status }: { status: SubmissionStatus }) {
  const s = SUB_STATUS[status];
  return (
    <span
      className="inline-block rounded-sm px-[7px] py-[2px] text-micro uppercase tracking-[0.4px]"
      style={{ background: s.bg, color: s.text, border: `0.5px solid ${s.border}` }}
    >
      {s.label}
    </span>
  );
}

// ── Upload page modal ─────────────────────────────────────────────────────────

function UploadPageRow({ submissionId, onUploaded }: { submissionId: string; onUploaded: () => void }) {
  const qc = useQueryClient();
  const [dragging, setDragging] = useState(false);

  const mutation = useMutation({
    mutationFn: (file: File) => studentsApi.uploadPage(submissionId, file),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["submissions"] });
      onUploaded();
    },
  });

  const handle = (file: File) => {
    mutation.mutate(file);
  };

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => { e.preventDefault(); setDragging(false); const f = e.dataTransfer.files[0]; if (f) handle(f); }}
      className="mt-2 flex flex-col items-center justify-center rounded-md py-4 transition-all"
      style={{
        border: `0.5px dashed ${dragging ? "#1B3A6B" : "var(--border-strong)"}`,
        background: dragging ? "#EEF3FA" : "var(--bg-subtle)",
      }}
    >
      {mutation.isPending ? (
        <p className="text-small" style={{ color: "var(--text-muted)" }}>Uploading…</p>
      ) : mutation.isSuccess ? (
        <p className="text-small" style={{ color: "#1A6640" }}>Page uploaded.</p>
      ) : (
        <>
          <Upload size={16} style={{ color: "var(--text-muted)", marginBottom: "6px" }} />
          <p className="text-small mb-2" style={{ color: "var(--text-muted)" }}>
            Drop image here or
          </p>
          <label
            className="cursor-pointer rounded-md px-3 text-small font-medium text-white"
            style={{ height: "28px", display: "flex", alignItems: "center", background: "#1B2A4A" }}
          >
            Browse
            <input
              type="file"
              accept=".jpg,.jpeg,.png,.heic,.pdf"
              className="hidden"
              onChange={(e) => { const f = e.target.files?.[0]; if (f) handle(f); }}
            />
          </label>
          {mutation.isError && (
            <p className="mt-2 text-small" style={{ color: "#8C1A1A" }}>Upload failed. Check file type/size.</p>
          )}
        </>
      )}
    </div>
  );
}

// ── Submissions section ───────────────────────────────────────────────────────

function SubmissionsSection({ assignmentId, totalMarks }: { assignmentId: string; totalMarks: number }) {
  const qc = useQueryClient();
  const [addingFor, setAddingFor] = useState<string | null>(null); // student_id being added
  const [uploadingFor, setUploadingFor] = useState<string | null>(null); // submission_id for upload
  const [pendingStudentId, setPendingStudentId] = useState<string | null>(null);
  const [createError, setCreateError] = useState<string | null>(null);

  const { data: students } = useQuery({
    queryKey: ["students"],
    queryFn: () => studentsApi.list().then((r) => r.data),
  });

  const { data: submissions, refetch } = useQuery({
    queryKey: ["submissions", assignmentId],
    queryFn: () => studentsApi.listSubmissions(assignmentId).then((r) => r.data),
  });

  const createMutation = useMutation({
    mutationFn: (studentId: string) => studentsApi.createSubmission(assignmentId, studentId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["submissions", assignmentId] });
      setAddingFor(null);
      setPendingStudentId(null);
      setCreateError(null);
    },
    onError: (err: unknown) => {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Failed to add submission. Please try again.";
      setCreateError(msg);
      setPendingStudentId(null);
    },
  });

  const submittedStudentIds = new Set((submissions ?? []).map((s) => s.student_id));
  const eligibleStudents = (students?.items ?? []).filter((s) => !submittedStudentIds.has(s.id));
  const reviewCount = (submissions ?? []).filter((s) => s.status === "review_needed").length;

  return (
    <div className="mt-8">
      <div className="flex items-center justify-between mb-3">
        <p className="text-h3 uppercase tracking-[0.5px] font-semibold" style={{ color: "var(--text-secondary)" }}>
          Submissions ({submissions?.length ?? 0})
        </p>
        <div className="flex items-center gap-2">
          {reviewCount > 0 && (
            <Link
              href={`/assignments/${assignmentId}/review`}
              className="flex items-center gap-1.5 rounded-md px-3 text-small font-medium transition-all"
              style={{
                height: "30px",
                background: "#FFF4E0",
                color: "#9A5500",
                border: "0.5px solid #FDDCAA",
              }}
            >
              <ClipboardCheck size={12} />
              {reviewCount} need review
            </Link>
          )}
          {eligibleStudents.length > 0 && !addingFor && (
            <button
              onClick={() => setAddingFor("select")}
              className="flex items-center gap-1.5 rounded-md px-3 text-small font-medium transition-all"
              style={{ height: "30px", border: "0.5px solid var(--border-strong)", color: "var(--text-primary)" }}
            >
              <UserPlus size={12} /> Add submission
            </button>
          )}
        </div>
      </div>

      {/* Student picker */}
      {addingFor === "select" && (
        <div
          className="mb-3 rounded-lg p-3"
          style={{ background: "var(--bg-subtle)", border: "0.5px solid var(--border-default)" }}
        >
          <p className="text-small mb-2" style={{ color: "var(--text-muted)" }}>
            Select a student to add a submission:
          </p>
          <div className="flex flex-wrap gap-2">
            {eligibleStudents.map((s) => {
              const isPending = pendingStudentId === s.id;
              const isOtherPending = createMutation.isPending && !isPending;
              return (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => {
                    if (createMutation.isPending) return;
                    setCreateError(null);
                    setPendingStudentId(s.id);
                    createMutation.mutate(s.id);
                  }}
                  disabled={isOtherPending}
                  className="rounded-md px-3 text-small font-medium transition-all"
                  style={{
                    height: "28px",
                    border: `0.5px solid ${isPending ? "#1B2A4A" : "var(--border-strong)"}`,
                    color: isPending ? "#FFFFFF" : "var(--text-primary)",
                    background: isPending ? "#1B2A4A" : "var(--bg-surface)",
                    cursor: isOtherPending ? "not-allowed" : "pointer",
                    opacity: isOtherPending ? 0.5 : 1,
                  }}
                  onMouseEnter={(e) => {
                    if (!isPending && !isOtherPending) {
                      (e.currentTarget as HTMLElement).style.background = "var(--bg-hover)";
                    }
                  }}
                  onMouseLeave={(e) => {
                    if (!isPending && !isOtherPending) {
                      (e.currentTarget as HTMLElement).style.background = "var(--bg-surface)";
                    }
                  }}
                >
                  {isPending ? "Adding…" : (
                    <>
                      {s.name}{" "}
                      <span style={{ color: isPending ? "rgba(255,255,255,0.7)" : "var(--text-muted)" }}>
                        ({s.roll_number})
                      </span>
                    </>
                  )}
                </button>
              );
            })}
          </div>
          {createError && (
            <p
              className="mt-2 rounded-md px-3 py-2 text-small"
              style={{ background: "#FEF2F2", color: "#8C1A1A", border: "0.5px solid #FDDEDE" }}
            >
              {createError}
            </p>
          )}
          <button
            type="button"
            onClick={() => { setAddingFor(null); setCreateError(null); setPendingStudentId(null); }}
            className="mt-2 text-small"
            style={{ color: "var(--text-muted)" }}
          >
            Cancel
          </button>
        </div>
      )}

      {/* Submissions table */}
      <div
        className="overflow-hidden rounded-lg"
        style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
      >
        <div
          className="grid grid-cols-[1fr_100px_80px_80px_120px_28px] px-3 py-2"
          style={{ background: "var(--bg-subtle)", borderBottom: "0.5px solid var(--border-default)" }}
        >
          {["Student", "Roll No.", "Pages", "Score", "Status", ""].map((col, idx) => (
            <span key={`${col}-${idx}`} className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
              {col}
            </span>
          ))}
        </div>

        {!submissions || submissions.length === 0 ? (
          <div className="py-10 text-center text-small" style={{ color: "var(--text-muted)" }}>
            No submissions yet.
          </div>
        ) : (
          submissions.map((sub: SubmissionListItem, i: number) => {
            const isReviewable = sub.status === "graded" || sub.status === "review_needed";
            return (
            <div key={sub.id}>
              <div
                className="grid grid-cols-[1fr_100px_80px_80px_120px_28px] items-center px-3 cursor-pointer"
                style={{
                  paddingTop: "7px",
                  paddingBottom: "7px",
                  borderTop: i > 0 ? "0.5px solid var(--border-default)" : undefined,
                  background: uploadingFor === sub.id ? "var(--bg-hover)" : undefined,
                }}
                onClick={() => {
                  if (isReviewable) return; // handled by Link below
                  setUploadingFor(uploadingFor === sub.id ? null : sub.id);
                }}
              >
                <span className="text-body font-medium" style={{ color: "var(--text-primary)" }}>
                  {sub.student_name}
                </span>
                <span className="font-mono text-small" style={{ color: "var(--text-muted)" }}>
                  {sub.student_roll_number}
                </span>
                <span className="font-mono text-small" style={{ color: "var(--text-secondary)" }}>
                  {sub.page_count}
                </span>
                <span className="font-mono text-body font-semibold" style={{ color: "var(--text-primary)" }}>
                  {sub.total_score !== null ? `${sub.total_score}/${totalMarks}` : "—"}
                </span>
                <SubStatusBadge status={sub.status} />
                {isReviewable ? (
                  <Link
                    href={`/submissions/${sub.id}/review`}
                    onClick={(e) => e.stopPropagation()}
                    title="Open review"
                    style={{ color: "var(--text-muted)" }}
                  >
                    <ArrowRight size={14} />
                  </Link>
                ) : (
                  <span />
                )}
              </div>

              {uploadingFor === sub.id && sub.status === "pending" && (
                <div className="px-3 pb-3">
                  <UploadPageRow
                    submissionId={sub.id}
                    onUploaded={() => { refetch(); }}
                  />
                </div>
              )}
            </div>
            );
          })
        )}
      </div>

      {students && students.items.length === 0 && (
        <p className="mt-3 text-small" style={{ color: "var(--text-muted)" }}>
          No students found.{" "}
          <Link href="/students" style={{ color: "#1B2A4A", fontWeight: 500 }}>Add students first.</Link>
        </p>
      )}
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function AssignmentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const [showAddQuestion, setShowAddQuestion] = useState(false);
  const [publishError, setPublishError] = useState<string | null>(null);

  const { data: assignment, isLoading, isError } = useQuery({
    queryKey: ["assignment", id],
    queryFn: () => assignmentsApi.get(id).then((r) => r.data),
  });

  const publishMutation = useMutation({
    mutationFn: () => assignmentsApi.publish(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["assignment", id] });
      qc.invalidateQueries({ queryKey: ["assignments"] });
      setPublishError(null);
    },
    onError: (err: unknown) => {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Failed to publish assignment.";
      setPublishError(msg);
    },
  });

  if (isLoading) {
    return (
      <div className="text-small" style={{ color: "var(--text-muted)" }}>
        Loading…
      </div>
    );
  }

  if (isError || !assignment) {
    return (
      <div className="text-small" style={{ color: "#8C1A1A" }}>
        Assignment not found.
      </div>
    );
  }

  const isDraft = assignment.status === "draft";
  const questionsTotal = assignment.questions.reduce((s, q) => s + q.max_score, 0);
  const marksMatch = questionsTotal === assignment.total_marks;

  return (
    <div className="max-w-[720px]">
      {/* Back */}
      <Link
        href="/assignments"
        className="mb-5 flex items-center gap-1.5 text-small"
        style={{ color: "var(--text-muted)" }}
      >
        <ArrowLeft size={14} /> Back to assignments
      </Link>

      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
              {assignment.title}
            </h1>
            <StatusBadge status={assignment.status} />
          </div>
          <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
            {assignment.subject}
            {assignment.description ? ` — ${assignment.description}` : ""}
          </p>
        </div>

        {isDraft ? (
          <button
            onClick={() => { setPublishError(null); publishMutation.mutate(); }}
            disabled={publishMutation.isPending || !marksMatch || assignment.questions.length === 0}
            className="flex items-center gap-2 rounded-md px-4 text-body font-medium text-white transition-all shrink-0"
            style={{
              height: "36px",
              background: "#1A7A55",
              opacity: (!marksMatch || assignment.questions.length === 0 || publishMutation.isPending) ? 0.5 : 1,
            }}
            title={!marksMatch ? `Question totals (${questionsTotal}) must match total marks (${assignment.total_marks})` : ""}
          >
            <CheckCircle size={14} />
            {publishMutation.isPending ? "Publishing…" : "Publish"}
          </button>
        ) : (
          <Link
            href={`/assignments/${id}/analytics`}
            className="flex items-center gap-2 rounded-md px-4 text-body font-medium transition-all shrink-0"
            style={{
              height: "36px",
              border: "0.5px solid var(--border-strong)",
              color: "var(--text-primary)",
            }}
          >
            <BarChart3 size={14} />
            View analytics
          </Link>
        )}
      </div>

      {/* Marks tally */}
      <div
        className="mt-4 flex items-center gap-4 rounded-md px-4 py-2"
        style={{
          background: marksMatch && assignment.questions.length > 0 ? "#E8F6EE" : "var(--bg-subtle)",
          border: `0.5px solid ${marksMatch && assignment.questions.length > 0 ? "#D1EFE1" : "var(--border-default)"}`,
        }}
      >
        <span className="text-small" style={{ color: "var(--text-muted)" }}>Total marks</span>
        <span className="font-mono font-semibold text-body" style={{ color: "var(--text-primary)" }}>
          {assignment.total_marks}
        </span>
        <span className="text-small" style={{ color: "var(--text-muted)" }}>Questions total</span>
        <span
          className="font-mono font-semibold text-body"
          style={{ color: marksMatch ? "#1A6640" : "#9A5500" }}
        >
          {questionsTotal}
        </span>
        {marksMatch && assignment.questions.length > 0 && (
          <span className="text-small" style={{ color: "#1A6640" }}>✓ Matches</span>
        )}
        {!marksMatch && assignment.questions.length > 0 && (
          <span className="text-small" style={{ color: "#9A5500" }}>
            {questionsTotal > assignment.total_marks ? "Over by" : "Short by"}{" "}
            {Math.abs(questionsTotal - assignment.total_marks)} pts
          </span>
        )}
      </div>

      {publishError && (
        <p
          className="mt-3 rounded-md px-3 py-2 text-small"
          style={{ background: "#FEF2F2", color: "#8C1A1A", border: "0.5px solid #FDDEDE" }}
        >
          {publishError}
        </p>
      )}

      {/* Questions section */}
      <div className="mt-6">
        <div className="flex items-center justify-between mb-3">
          <p className="text-h3 uppercase tracking-[0.5px] font-semibold" style={{ color: "var(--text-secondary)" }}>
            Questions ({assignment.questions.length})
          </p>
          {isDraft && !showAddQuestion && (
            <button
              onClick={() => setShowAddQuestion(true)}
              className="flex items-center gap-1.5 rounded-md px-3 text-small font-medium transition-all"
              style={{
                height: "30px",
                border: "0.5px solid var(--border-strong)",
                color: "var(--text-primary)",
              }}
            >
              <Plus size={12} /> Add question
            </button>
          )}
        </div>

        <div className="space-y-2">
          {assignment.questions.map((q) => (
            <QuestionCard
              key={q.id}
              question={q}
              assignmentId={id}
              isDraft={isDraft}
            />
          ))}

          {assignment.questions.length === 0 && !showAddQuestion && (
            <div
              className="flex items-center justify-center rounded-lg py-10"
              style={{ background: "var(--bg-subtle)", border: "0.5px dashed var(--border-strong)" }}
            >
              <p className="text-small" style={{ color: "var(--text-muted)" }}>
                No questions yet. Click{" "}
                <button
                  onClick={() => setShowAddQuestion(true)}
                  className="font-medium"
                  style={{ color: "var(--text-primary)" }}
                >
                  Add question
                </button>{" "}
                to start.
              </p>
            </div>
          )}

          {showAddQuestion && (
            <AddQuestionForm
              assignmentId={id}
              questionCount={assignment.questions.length}
              onDone={() => setShowAddQuestion(false)}
            />
          )}
        </div>
      </div>

      {/* Submissions — only shown when assignment is published */}
      {!isDraft && (
        <SubmissionsSection assignmentId={id} totalMarks={assignment.total_marks} />
      )}
    </div>
  );
}
