/**
 * Student dashboard — list of the student's submissions. Tapping a graded one
 * opens the detail page with feedback. Pending/processing rows are read-only.
 */
"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { studentPortalApi, type StudentSubmissionListItem } from "@/lib/api";

const statusBadge: Record<string, { bg: string; fg: string; border: string; label: string }> = {
  pending: { bg: "#F8F9FB", fg: "#5C6470", border: "#EEF1F5", label: "Pending" },
  processing: { bg: "#EEF3FA", fg: "#1B2A4A", border: "#DDE2EA", label: "Processing" },
  graded: { bg: "#E8F6EE", fg: "#1A6640", border: "#D1EFE1", label: "Graded" },
  review_needed: { bg: "#FFF4E0", fg: "#9A5500", border: "#FDDCAA", label: "Under review" },
};

export default function StudentDashboard() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["student-submissions"],
    queryFn: () => studentPortalApi.listSubmissions().then((r) => r.data),
  });

  return (
    <div>
      <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
        My submissions
      </h1>
      <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
        Tap a graded submission to view your score and feedback.
      </p>

      {isLoading && (
        <p className="mt-6 text-small" style={{ color: "var(--text-muted)" }}>
          Loading…
        </p>
      )}
      {isError && (
        <p className="mt-6 text-small" style={{ color: "#8C1A1A" }}>
          Could not load your submissions.
        </p>
      )}

      <div className="mt-5 space-y-2">
        {data?.length === 0 && (
          <div
            className="rounded-lg p-8 text-center"
            style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
          >
            <p className="text-small" style={{ color: "var(--text-muted)" }}>
              You don&apos;t have any submissions yet.
            </p>
          </div>
        )}
        {data?.map((s) => (
          <SubmissionRow key={s.submission_id} item={s} />
        ))}
      </div>
    </div>
  );
}

function SubmissionRow({ item }: { item: StudentSubmissionListItem }) {
  const badge = statusBadge[item.status] ?? statusBadge.pending;
  const isOpenable = item.status === "graded" || item.status === "review_needed";

  const inner = (
    <div
      className="rounded-lg p-4 transition-colors"
      style={{
        background: "var(--bg-surface)",
        border: "0.5px solid var(--border-default)",
      }}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="truncate text-body font-medium" style={{ color: "var(--text-primary)" }}>
            {item.assignment_title}
          </p>
          <p className="mt-0.5 text-micro" style={{ color: "var(--text-muted)" }}>
            {item.subject}
          </p>
        </div>
        {item.total_score != null ? (
          <div className="text-right">
            <p className="font-mono text-h2 font-bold" style={{ color: "var(--text-primary)" }}>
              {item.total_score}
              <span className="text-small font-normal" style={{ color: "var(--text-muted)" }}>
                /{item.total_marks}
              </span>
            </p>
          </div>
        ) : (
          <span className="font-mono text-h2" style={{ color: "var(--text-muted)" }}>
            —
          </span>
        )}
      </div>
      <div className="mt-3 flex items-center justify-between">
        <span
          className="rounded-md px-2 py-0.5 text-micro uppercase tracking-[0.4px]"
          style={{ background: badge.bg, color: badge.fg, border: `0.5px solid ${badge.border}` }}
        >
          {badge.label}
        </span>
        <span className="text-micro" style={{ color: "var(--text-muted)" }}>
          {new Date(item.submitted_at).toLocaleDateString()}
        </span>
      </div>
    </div>
  );

  if (!isOpenable) return inner;
  return (
    <Link href={`/student/submissions/${item.submission_id}`} className="block">
      {inner}
    </Link>
  );
}
