/**
 * Dashboard home — top-line teacher KPIs + recent activity feed.
 * Backed by GET /api/dashboard/summary.
 */
"use client";

import Link from "next/link";
import { formatDistanceToNow } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";
import {
  Clock,
  ClipboardCheck,
  FileCheck2,
  BookOpen,
  ArrowRight,
  CheckCircle,
  AlertTriangle,
  Lock,
  Upload,
} from "lucide-react";

import { ActivityItem, ActivityKind, analyticsApi } from "@/lib/api";

// Estimated time, in minutes, that a teacher saves per submission graded by AI.
const MINUTES_SAVED_PER_SUBMISSION = 6;

function StatCard({
  icon: Icon,
  label,
  value,
  hint,
  accentColor,
}: {
  icon: typeof Clock;
  label: string;
  value: string;
  hint?: string;
  accentColor?: string;
}) {
  return (
    <div
      className="rounded-lg p-4"
      style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
    >
      <div className="flex items-center gap-2">
        <Icon size={14} style={{ color: accentColor ?? "var(--text-muted)" }} />
        <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
          {label}
        </p>
      </div>
      <p
        className="mt-2 font-mono text-h1 font-bold"
        style={{ color: accentColor ?? "var(--text-primary)" }}
      >
        {value}
      </p>
      {hint && (
        <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
          {hint}
        </p>
      )}
    </div>
  );
}

function formatDuration(minutes: number): string {
  if (minutes < 60) return `${Math.round(minutes)}m`;
  const hours = Math.floor(minutes / 60);
  const mins = Math.round(minutes % 60);
  if (hours < 10 && mins) return `${hours}h ${mins}m`;
  return `${hours}h`;
}

const ACTIVITY_META: Record<ActivityKind, { icon: typeof Clock; color: string; label: string }> = {
  submitted:     { icon: Upload,        color: "var(--text-muted)", label: "Submitted" },
  graded:        { icon: CheckCircle,   color: "#1A7A55",           label: "Graded" },
  review_needed: { icon: AlertTriangle, color: "#9A5500",           label: "Flagged" },
  finalized:     { icon: Lock,          color: "#1A6640",           label: "Finalized" },
};

function ActivityRow({ item }: { item: ActivityItem }) {
  const meta = ACTIVITY_META[item.kind];
  const Icon = meta.icon;

  return (
    <Link
      href={
        item.kind === "graded" || item.kind === "review_needed" || item.kind === "finalized"
          ? `/submissions/${item.submission_id}/review`
          : `/assignments/${item.assignment_id}`
      }
      className="grid grid-cols-[20px_1fr_120px_80px] items-center gap-3 px-3 py-2 transition-all"
      style={{ borderBottom: "0.5px solid var(--border-default)" }}
    >
      <Icon size={14} style={{ color: meta.color }} />
      <div>
        <p className="text-body" style={{ color: "var(--text-primary)" }}>
          <span className="font-medium">{item.student_name}</span>{" "}
          <span style={{ color: "var(--text-muted)" }}>· {meta.label.toLowerCase()} ·</span>{" "}
          <span style={{ color: "var(--text-secondary)" }}>{item.assignment_title}</span>
        </p>
      </div>
      <span className="font-mono text-small" style={{ color: "var(--text-muted)" }}>
        {item.total_score != null
          ? `${Number(item.total_score).toFixed(0)}/${item.total_marks}`
          : "—"}
      </span>
      <span className="text-small text-right" style={{ color: "var(--text-muted)" }}>
        {formatDistanceToNow(new Date(item.at))}
      </span>
    </Link>
  );
}

export default function DashboardPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: () => analyticsApi.dashboardSummary().then((r) => r.data),
  });

  const minutesSaved = (data?.total_graded ?? 0) * MINUTES_SAVED_PER_SUBMISSION;
  const turnaround = data?.avg_turnaround_minutes;

  return (
    <div className="max-w-[1080px]">
      <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
        Dashboard
      </h1>
      <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
        Overview of your active grading work.
      </p>

      {isError && (
        <p
          className="mt-4 rounded-md px-3 py-2 text-small"
          style={{ background: "#FEF2F2", color: "#8C1A1A", border: "0.5px solid #FDDEDE" }}
        >
          Could not load dashboard summary. Please refresh.
        </p>
      )}

      {/* Stat tiles */}
      <div className="mt-6 grid gap-3 grid-cols-1 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          icon={Clock}
          label="Time saved"
          value={formatDuration(minutesSaved)}
          hint={`~${MINUTES_SAVED_PER_SUBMISSION}m × ${data?.total_graded ?? 0} graded`}
          accentColor="#1A7A55"
        />
        <StatCard
          icon={FileCheck2}
          label="Graded this week"
          value={isLoading ? "—" : String(data?.graded_this_week ?? 0)}
          hint={
            turnaround != null
              ? `Avg turnaround ${formatDuration(turnaround)}`
              : "No turnaround data yet"
          }
        />
        <StatCard
          icon={ClipboardCheck}
          label="Pending review"
          value={isLoading ? "—" : String(data?.pending_review ?? 0)}
          hint="Need human attention"
          accentColor={data?.pending_review ? "#9A5500" : undefined}
        />
        <StatCard
          icon={BookOpen}
          label="Active assignments"
          value={isLoading ? "—" : String(data?.active_assignments ?? 0)}
          hint="Open for submissions"
        />
      </div>

      {/* Recent activity + quick actions */}
      <div className="mt-8 grid gap-4 lg:grid-cols-[1fr_320px]">
        {/* Activity feed */}
        <div>
          <p
            className="mb-2 text-h3 uppercase tracking-[0.5px] font-semibold"
            style={{ color: "var(--text-secondary)" }}
          >
            Recent activity
          </p>
          <div
            className="overflow-hidden rounded-lg"
            style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
          >
            {isLoading ? (
              <div className="py-8 text-center text-small" style={{ color: "var(--text-muted)" }}>
                Loading…
              </div>
            ) : !data || data.recent_activity.length === 0 ? (
              <div className="py-12 text-center text-small" style={{ color: "var(--text-muted)" }}>
                No recent activity yet — submissions will appear here once students upload work.
              </div>
            ) : (
              data.recent_activity.map((item) => (
                <ActivityRow key={`${item.submission_id}-${item.kind}`} item={item} />
              ))
            )}
          </div>
        </div>

        {/* Quick actions */}
        <div>
          <p
            className="mb-2 text-h3 uppercase tracking-[0.5px] font-semibold"
            style={{ color: "var(--text-secondary)" }}
          >
            Quick actions
          </p>
          <div className="space-y-2">
            <Link
              href="/review"
              className="flex items-center justify-between rounded-lg px-4 py-3 transition-all"
              style={{
                background: "var(--bg-surface)",
                border: "0.5px solid var(--border-default)",
              }}
            >
              <div className="flex items-center gap-3">
                <ClipboardCheck
                  size={16}
                  style={{ color: data?.pending_review ? "#9A5500" : "var(--text-muted)" }}
                />
                <div>
                  <p className="text-body font-medium" style={{ color: "var(--text-primary)" }}>
                    Review queue
                  </p>
                  <p className="text-small" style={{ color: "var(--text-muted)" }}>
                    {data?.pending_review === 0 ? "All caught up" : `${data?.pending_review ?? 0} awaiting review`}
                  </p>
                </div>
              </div>
              <ArrowRight size={14} style={{ color: "var(--text-muted)" }} />
            </Link>

            <Link
              href="/assignments"
              className="flex items-center justify-between rounded-lg px-4 py-3 transition-all"
              style={{
                background: "var(--bg-surface)",
                border: "0.5px solid var(--border-default)",
              }}
            >
              <div className="flex items-center gap-3">
                <BookOpen size={16} style={{ color: "var(--text-muted)" }} />
                <div>
                  <p className="text-body font-medium" style={{ color: "var(--text-primary)" }}>
                    Assignments
                  </p>
                  <p className="text-small" style={{ color: "var(--text-muted)" }}>
                    Manage rubrics and submissions
                  </p>
                </div>
              </div>
              <ArrowRight size={14} style={{ color: "var(--text-muted)" }} />
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
