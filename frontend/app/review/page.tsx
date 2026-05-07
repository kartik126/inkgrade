/**
 * Global review hub — assignments with submissions waiting on teacher review.
 */
"use client";

import Link from "next/link";
import { useQueries, useQuery } from "@tanstack/react-query";
import { ClipboardCheck, ArrowRight } from "lucide-react";

import { Assignment, ReviewQueueItem, assignmentsApi, gradingApi } from "@/lib/api";

export default function GlobalReviewPage() {
  const { data: assignmentList } = useQuery({
    queryKey: ["assignments"],
    queryFn: () => assignmentsApi.list(1, 100).then((r) => r.data),
  });

  const assignments = assignmentList?.items ?? [];

  const queueQueries = useQueries({
    queries: assignments.map((a: Assignment) => ({
      queryKey: ["review-queue", a.id],
      queryFn: () => gradingApi.reviewQueue(a.id).then((r) => r.data),
      enabled: a.status !== "draft",
    })),
  });

  const summaries = assignments.map((a, i) => {
    const queue: ReviewQueueItem[] | undefined = queueQueries[i]?.data;
    const minConf = queue
      ?.map((q) => (q.min_confidence != null ? Number(q.min_confidence) : null))
      .filter((v): v is number => v != null);
    return {
      assignment: a,
      count: queue?.length ?? 0,
      lowestConfidence: minConf && minConf.length > 0 ? Math.min(...minConf) : null,
      isLoading: queueQueries[i]?.isLoading ?? false,
    };
  });

  const withReviews = summaries.filter((s) => s.count > 0);
  const totalToReview = withReviews.reduce((sum, s) => sum + s.count, 0);

  return (
    <div className="max-w-[960px]">
      <div className="flex items-center gap-3">
        <ClipboardCheck size={20} style={{ color: "#9A5500" }} />
        <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
          Review Queue
        </h1>
      </div>
      <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
        {totalToReview === 0
          ? "Nothing waiting — all submissions have been graded or finalized."
          : `${totalToReview} submission${totalToReview === 1 ? "" : "s"} awaiting your review across ${withReviews.length} assignment${withReviews.length === 1 ? "" : "s"}.`}
      </p>

      <div className="mt-6 space-y-2">
        {withReviews.length === 0 && !queueQueries.some((q) => q.isLoading) && assignments.length > 0 && (
          <div
            className="flex items-center justify-center rounded-lg py-12"
            style={{ background: "var(--bg-subtle)", border: "0.5px dashed var(--border-strong)" }}
          >
            <p className="text-small" style={{ color: "var(--text-muted)" }}>
              You&apos;re all caught up.
            </p>
          </div>
        )}

        {withReviews.map(({ assignment, count, lowestConfidence }) => (
          <Link
            key={assignment.id}
            href={`/assignments/${assignment.id}/review`}
            className="grid grid-cols-[1fr_120px_120px_24px] items-center gap-4 rounded-lg px-4 py-3 transition-all"
            style={{
              background: "var(--bg-surface)",
              border: "0.5px solid var(--border-default)",
            }}
          >
            <div>
              <p className="text-body font-medium" style={{ color: "var(--text-primary)" }}>
                {assignment.title}
              </p>
              <p className="text-small" style={{ color: "var(--text-muted)" }}>
                {assignment.subject}
              </p>
            </div>
            <div>
              <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
                Pending
              </p>
              <p className="font-mono text-h2 font-semibold" style={{ color: "#9A5500" }}>
                {count}
              </p>
            </div>
            <div>
              <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
                Min confidence
              </p>
              <p className="font-mono text-body" style={{ color: "var(--text-primary)" }}>
                {lowestConfidence != null ? `${(lowestConfidence * 100).toFixed(0)}%` : "—"}
              </p>
            </div>
            <ArrowRight size={14} style={{ color: "var(--text-muted)" }} />
          </Link>
        ))}
      </div>
    </div>
  );
}
