/**
 * Student profile / progress page — score history line chart + AI-derived
 * strengths and weaknesses.
 */
"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowLeft, TrendingUp, TrendingDown } from "lucide-react";

import { StudentSubmissionPoint, analyticsApi } from "@/lib/api";

function initials(name: string): string {
  return name.split(" ").map((w) => w[0]).slice(0, 2).join("").toUpperCase();
}

export default function StudentProgressPage() {
  const { id } = useParams<{ id: string }>();

  const { data, isLoading, isError } = useQuery({
    queryKey: ["student-progress", id],
    queryFn: () => analyticsApi.studentProgress(id).then((r) => r.data),
  });

  if (isLoading) {
    return <div className="text-small" style={{ color: "var(--text-muted)" }}>Loading…</div>;
  }
  if (isError || !data) {
    return <div className="text-small" style={{ color: "#8C1A1A" }}>Student not found.</div>;
  }

  const chartData = data.submissions
    .filter((s) => s.score_pct != null)
    .map((s, idx) => ({
      label: s.assignment_title.length > 24 ? `#${idx + 1}` : s.assignment_title,
      fullTitle: s.assignment_title,
      pct: s.score_pct,
      raw: s.total_score,
      max: s.total_marks,
      subject: s.subject,
    }));

  return (
    <div className="max-w-[1100px]">
      <Link
        href="/students"
        className="mb-5 flex items-center gap-1.5 text-small"
        style={{ color: "var(--text-muted)" }}
      >
        <ArrowLeft size={14} /> Back to students
      </Link>

      {/* Header */}
      <div className="flex items-center gap-4">
        <div
          className="flex h-12 w-12 items-center justify-center rounded-full text-body font-semibold"
          style={{ background: "#EEF3FA", color: "#1B2A4A" }}
        >
          {initials(data.student_name)}
        </div>
        <div className="flex-1">
          <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
            {data.student_name}
          </h1>
          <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
            Class {data.class_name} · Section {data.section} · Roll {data.student_roll_number}
          </p>
        </div>
        {data.average_score_pct != null && (
          <div className="text-right">
            <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
              Average
            </p>
            <p className="font-mono text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
              {data.average_score_pct.toFixed(0)}%
            </p>
          </div>
        )}
      </div>

      {/* Score history chart */}
      <div className="mt-6">
        <p
          className="mb-2 text-h3 uppercase tracking-[0.5px] font-semibold"
          style={{ color: "var(--text-secondary)" }}
        >
          Score history
        </p>
        <div
          className="rounded-lg p-4"
          style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
        >
          {chartData.length === 0 ? (
            <p className="py-12 text-center text-small" style={{ color: "var(--text-muted)" }}>
              No graded assignments yet.
            </p>
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={chartData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="2 4" stroke="#EEF1F5" vertical={false} />
                <XAxis
                  dataKey="label"
                  tick={{ fontSize: 11, fill: "#6B7280" }}
                  axisLine={{ stroke: "#DDE2EA" }}
                  tickLine={false}
                />
                <YAxis
                  domain={[0, 100]}
                  tick={{ fontSize: 11, fill: "#6B7280" }}
                  axisLine={{ stroke: "#DDE2EA" }}
                  tickLine={false}
                  tickFormatter={(v: number) => `${v}%`}
                />
                <Tooltip
                  contentStyle={{
                    background: "#FFFFFF",
                    border: "0.5px solid #DDE2EA",
                    borderRadius: 6,
                    fontSize: 12,
                  }}
                  labelFormatter={(_label, payload) => {
                    const first = (payload as unknown as Array<{ payload?: { fullTitle?: string } }>)?.[0];
                    return first?.payload?.fullTitle ?? "";
                  }}
                  formatter={(value, _name, item) => {
                    const pct = Number(value);
                    const data = (item as unknown as { payload?: { raw?: string; max?: number } })?.payload;
                    const raw = data?.raw;
                    const max = data?.max;
                    return [
                      raw != null && max != null
                        ? `${raw}/${max} (${pct.toFixed(0)}%)`
                        : `${pct.toFixed(0)}%`,
                      "Score",
                    ];
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="pct"
                  stroke="#1A7A55"
                  strokeWidth={2}
                  dot={{ fill: "#1A7A55", r: 4 }}
                  activeDot={{ r: 6 }}
                />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Strengths + weaknesses */}
      <div className="mt-6 grid gap-3 sm:grid-cols-2">
        <div
          className="rounded-lg p-4"
          style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
        >
          <div className="mb-3 flex items-center gap-2">
            <TrendingUp size={14} style={{ color: "#1A6640" }} />
            <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "#1A6640" }}>
              Strengths
            </p>
          </div>
          {data.strengths.length === 0 ? (
            <p className="text-small" style={{ color: "var(--text-muted)" }}>
              No feedback themes yet.
            </p>
          ) : (
            <ul className="space-y-1 list-disc pl-4">
              {data.strengths.map((s, i) => (
                <li key={i} className="text-small" style={{ color: "var(--text-secondary)" }}>{s}</li>
              ))}
            </ul>
          )}
        </div>
        <div
          className="rounded-lg p-4"
          style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
        >
          <div className="mb-3 flex items-center gap-2">
            <TrendingDown size={14} style={{ color: "#9A5500" }} />
            <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "#9A5500" }}>
              Areas to improve
            </p>
          </div>
          {data.areas_for_improvement.length === 0 ? (
            <p className="text-small" style={{ color: "var(--text-muted)" }}>
              No feedback themes yet.
            </p>
          ) : (
            <ul className="space-y-1 list-disc pl-4">
              {data.areas_for_improvement.map((s, i) => (
                <li key={i} className="text-small" style={{ color: "var(--text-secondary)" }}>{s}</li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Submissions list */}
      <div className="mt-8">
        <p
          className="mb-2 text-h3 uppercase tracking-[0.5px] font-semibold"
          style={{ color: "var(--text-secondary)" }}
        >
          Submissions ({data.submissions.length})
        </p>
        <div
          className="overflow-hidden rounded-lg"
          style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
        >
          <div
            className="grid grid-cols-[1fr_120px_100px_120px_100px] px-3 py-2"
            style={{ background: "var(--bg-subtle)", borderBottom: "0.5px solid var(--border-default)" }}
          >
            {["Assignment", "Subject", "Score", "Status", ""].map((col, idx) => (
              <span
                key={`${col}-${idx}`}
                className="text-micro uppercase tracking-[0.4px]"
                style={{ color: "var(--text-muted)" }}
              >
                {col}
              </span>
            ))}
          </div>
          {data.submissions.length === 0 ? (
            <div className="py-10 text-center text-small" style={{ color: "var(--text-muted)" }}>
              No submissions yet.
            </div>
          ) : (
            data.submissions.map((s: StudentSubmissionPoint, i) => (
              <div
                key={`${s.assignment_id}-${i}`}
                className="grid grid-cols-[1fr_120px_100px_120px_100px] items-center px-3 py-2"
                style={{
                  borderTop: i > 0 ? "0.5px solid var(--border-default)" : undefined,
                }}
              >
                <Link
                  href={`/assignments/${s.assignment_id}`}
                  className="text-body font-medium"
                  style={{ color: "var(--text-primary)" }}
                >
                  {s.assignment_title}
                </Link>
                <span className="text-small" style={{ color: "var(--text-secondary)" }}>
                  {s.subject}
                </span>
                <span className="font-mono text-body font-semibold" style={{ color: "var(--text-primary)" }}>
                  {s.total_score != null
                    ? `${s.total_score}/${s.total_marks}`
                    : "—"}
                </span>
                <span className="text-small capitalize" style={{ color: "var(--text-muted)" }}>
                  {s.status.replace(/_/g, " ")}
                </span>
                {s.status === "graded" || s.status === "review_needed" ? (
                  <Link
                    href={`/submissions/${s.assignment_id}`}
                    style={{ color: "var(--text-muted)" }}
                  />
                ) : (
                  <span />
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
