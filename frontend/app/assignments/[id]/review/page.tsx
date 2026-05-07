/**
 * Review queue for one assignment — flagged submissions sorted by AI confidence.
 */
"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, AlertTriangle, ClipboardCheck } from "lucide-react";

import { ReviewQueueItem, assignmentsApi, gradingApi } from "@/lib/api";

function ConfidenceBadge({ value }: { value: number | null }) {
  if (value == null) {
    return (
      <span
        className="font-mono text-micro"
        style={{ color: "var(--text-muted)" }}
      >
        —
      </span>
    );
  }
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

export default function ReviewQueuePage() {
  const { id } = useParams<{ id: string }>();

  const { data: assignment } = useQuery({
    queryKey: ["assignment", id],
    queryFn: () => assignmentsApi.get(id).then((r) => r.data),
  });

  const { data: queue, isLoading } = useQuery({
    queryKey: ["review-queue", id],
    queryFn: () => gradingApi.reviewQueue(id).then((r) => r.data),
  });

  return (
    <div className="max-w-[960px]">
      <Link
        href={`/assignments/${id}`}
        className="mb-5 flex items-center gap-1.5 text-small"
        style={{ color: "var(--text-muted)" }}
      >
        <ArrowLeft size={14} /> Back to assignment
      </Link>

      <div className="flex items-center gap-3">
        <ClipboardCheck size={20} style={{ color: "#9A5500" }} />
        <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
          Review queue
        </h1>
      </div>
      {assignment && (
        <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
          {assignment.title} — {assignment.subject}
        </p>
      )}
      <p className="mt-3 text-small" style={{ color: "var(--text-secondary)" }}>
        Submissions flagged by the AI for human review, sorted by lowest confidence first.
      </p>

      {/* Queue table */}
      <div
        className="mt-6 overflow-hidden rounded-lg"
        style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
      >
        <div
          className="grid grid-cols-[1fr_100px_120px_80px_80px_120px] px-3 py-2"
          style={{ background: "var(--bg-subtle)", borderBottom: "0.5px solid var(--border-default)" }}
        >
          {["Student", "Roll No.", "Confidence", "Flags", "Score", ""].map((col) => (
            <span
              key={col}
              className="text-micro uppercase tracking-[0.4px]"
              style={{ color: "var(--text-muted)" }}
            >
              {col}
            </span>
          ))}
        </div>

        {isLoading ? (
          <div className="py-10 text-center text-small" style={{ color: "var(--text-muted)" }}>
            Loading…
          </div>
        ) : !queue || queue.length === 0 ? (
          <div className="py-10 text-center text-small" style={{ color: "var(--text-muted)" }}>
            Nothing to review — all submissions have either been graded or finalized.
          </div>
        ) : (
          queue.map((item: ReviewQueueItem, i: number) => (
            <div
              key={item.submission_id}
              className="grid grid-cols-[1fr_100px_120px_80px_80px_120px] items-center px-3"
              style={{
                paddingTop: "8px",
                paddingBottom: "8px",
                borderTop: i > 0 ? "0.5px solid var(--border-default)" : undefined,
              }}
            >
              <span className="text-body font-medium" style={{ color: "var(--text-primary)" }}>
                {item.student_name}
              </span>
              <span className="font-mono text-small" style={{ color: "var(--text-muted)" }}>
                {item.student_roll_number}
              </span>
              <ConfidenceBadge
                value={item.min_confidence != null ? Number(item.min_confidence) : null}
              />
              <span className="font-mono text-small" style={{ color: "var(--text-secondary)" }}>
                {item.flag_count}
              </span>
              <span className="font-mono text-body font-semibold" style={{ color: "var(--text-primary)" }}>
                {item.total_score != null ? `${item.total_score}/${item.total_marks}` : "—"}
              </span>
              <Link
                href={`/submissions/${item.submission_id}/review`}
                className="rounded-md px-3 text-small font-medium text-center transition-all"
                style={{
                  height: "30px",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  background: "#1B2A4A",
                  color: "#FFFFFF",
                }}
              >
                Open review
              </Link>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
