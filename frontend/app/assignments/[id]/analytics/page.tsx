/**
 * Assignment analytics page — score distribution, per-question performance,
 * students below threshold, and CSV export.
 */
"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowLeft, Download, AlertTriangle, Sparkles } from "lucide-react";

import { QuestionStat, analyticsApi, gradingApi } from "@/lib/api";

// ── CSV export helper ────────────────────────────────────────────────────────

function csvEscape(v: string | number): string {
  const s = String(v);
  if (/[",\n]/.test(s)) return `"${s.replace(/"/g, '""')}"`;
  return s;
}

function downloadCsv(filename: string, rows: (string | number)[][]) {
  const csv = rows.map((r) => r.map(csvEscape).join(",")).join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

// ── Heatmap cell colour ──────────────────────────────────────────────────────

function difficultyColor(d: number): { bg: string; text: string; border: string } {
  // 0 = trivial (green), 1 = nobody got it (red).
  if (d < 0.25) return { bg: "#E8F6EE", text: "#1A6640", border: "#D1EFE1" };
  if (d < 0.5)  return { bg: "#F8F9FB", text: "var(--text-primary)", border: "#EEF1F5" };
  if (d < 0.75) return { bg: "#FFF4E0", text: "#9A5500", border: "#FDDCAA" };
  return { bg: "#FEF2F2", text: "#8C1A1A", border: "#FDDEDE" };
}

// ── Page ─────────────────────────────────────────────────────────────────────

export default function AssignmentAnalyticsPage() {
  const { id } = useParams<{ id: string }>();

  const { data, isLoading, isError } = useQuery({
    queryKey: ["assignment-analytics", id],
    queryFn: () => analyticsApi.assignmentAnalytics(id).then((r) => r.data),
  });

  // Used only for CSV export to fetch the raw per-submission scores.
  const { data: queue } = useQuery({
    queryKey: ["review-queue", id],
    queryFn: () => gradingApi.reviewQueue(id).then((r) => r.data),
    enabled: data != null,
  });

  const histogramData = useMemo(
    () => data?.score_distribution.map((b) => ({ bin: b.label, count: b.count })) ?? [],
    [data]
  );

  const handleExport = () => {
    if (!data) return;
    const rows: (string | number)[][] = [
      ["Assignment", data.assignment_title],
      ["Total marks", data.total_marks],
      ["Total submissions", data.total_submissions],
      ["Graded count", data.graded_count],
      [],
      ["Score statistics"],
      ["Average", data.score_stats?.average.toFixed(2) ?? ""],
      ["Median", data.score_stats?.median.toFixed(2) ?? ""],
      ["Min", data.score_stats?.minimum ?? ""],
      ["Max", data.score_stats?.maximum ?? ""],
      ["Std deviation", data.score_stats?.std_deviation.toFixed(2) ?? ""],
      [],
      ["Per-question performance"],
      ["Q#", "Question", "Max", "Avg", "Difficulty", "Submissions"],
      ...data.question_stats.map((q) => [
        q.question_number,
        q.question_text,
        q.max_score,
        q.average_score.toFixed(2),
        q.difficulty.toFixed(2),
        q.submission_count,
      ]),
      [],
      ["Students below threshold"],
      ["Roll No.", "Name", "Score", "Total"],
      ...data.students_below_threshold.map((s) => [
        s.student_roll_number,
        s.student_name,
        s.total_score,
        s.total_marks,
      ]),
    ];
    if (queue && queue.length > 0) {
      rows.push([]);
      rows.push(["Submissions flagged for review"]);
      rows.push(["Roll No.", "Name", "Score", "Min confidence", "Flag count"]);
      queue.forEach((q) => {
        rows.push([
          q.student_roll_number,
          q.student_name,
          q.total_score ?? "",
          q.min_confidence ?? "",
          q.flag_count,
        ]);
      });
    }
    const slug = data.assignment_title.replace(/[^a-z0-9]+/gi, "-").toLowerCase();
    downloadCsv(`${slug}-analytics.csv`, rows);
  };

  if (isLoading) {
    return <div className="text-small" style={{ color: "var(--text-muted)" }}>Loading…</div>;
  }
  if (isError || !data) {
    return <div className="text-small" style={{ color: "#8C1A1A" }}>Could not load analytics.</div>;
  }

  const stats = data.score_stats;
  const weakIds = new Set(data.weakest_question_ids);

  return (
    <div className="max-w-[1100px]">
      <Link
        href={`/assignments/${id}`}
        className="mb-5 flex items-center gap-1.5 text-small"
        style={{ color: "var(--text-muted)" }}
      >
        <ArrowLeft size={14} /> Back to assignment
      </Link>

      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
            {data.assignment_title}
          </h1>
          <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
            {data.graded_count} of {data.total_submissions} submissions graded
          </p>
        </div>
        <button
          onClick={handleExport}
          className="flex items-center gap-2 rounded-md px-3 text-small font-medium transition-all"
          style={{ height: "32px", border: "0.5px solid var(--border-strong)", color: "var(--text-primary)" }}
        >
          <Download size={12} /> Export CSV
        </button>
      </div>

      {/* Stat tiles */}
      <div className="mt-6 grid gap-3 grid-cols-2 sm:grid-cols-3 lg:grid-cols-5">
        {[
          { label: "Average", val: stats?.average?.toFixed(1) ?? "—" },
          { label: "Median", val: stats?.median?.toFixed(1) ?? "—" },
          { label: "Min", val: stats?.minimum != null ? String(stats.minimum) : "—" },
          { label: "Max", val: stats?.maximum != null ? String(stats.maximum) : "—" },
          { label: "Std dev", val: stats?.std_deviation?.toFixed(1) ?? "—" },
        ].map(({ label, val }) => (
          <div
            key={label}
            className="rounded-lg p-3"
            style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
          >
            <p className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
              {label}
            </p>
            <p className="mt-1 font-mono text-h2 font-semibold" style={{ color: "var(--text-primary)" }}>
              {val}
              <span className="text-small font-normal" style={{ color: "var(--text-muted)" }}>
                {label === "Std dev" ? "" : ` / ${data.total_marks}`}
              </span>
            </p>
          </div>
        ))}
      </div>

      {/* Score distribution */}
      <div className="mt-8">
        <p
          className="mb-2 text-h3 uppercase tracking-[0.5px] font-semibold"
          style={{ color: "var(--text-secondary)" }}
        >
          Score distribution
        </p>
        <div
          className="rounded-lg p-4"
          style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
        >
          {data.graded_count === 0 ? (
            <p className="py-12 text-center text-small" style={{ color: "var(--text-muted)" }}>
              No graded submissions yet.
            </p>
          ) : (
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={histogramData}>
                <CartesianGrid strokeDasharray="2 4" stroke="#EEF1F5" vertical={false} />
                <XAxis
                  dataKey="bin"
                  tick={{ fontSize: 11, fill: "#6B7280" }}
                  axisLine={{ stroke: "#DDE2EA" }}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fontSize: 11, fill: "#6B7280" }}
                  axisLine={{ stroke: "#DDE2EA" }}
                  tickLine={false}
                />
                <Tooltip
                  cursor={{ fill: "rgba(27,42,74,0.04)" }}
                  contentStyle={{
                    background: "#FFFFFF",
                    border: "0.5px solid #DDE2EA",
                    borderRadius: 6,
                    fontSize: 12,
                  }}
                />
                <Bar dataKey="count" fill="#1B2A4A" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Per-question heatmap */}
      <div className="mt-8">
        <p
          className="mb-2 text-h3 uppercase tracking-[0.5px] font-semibold"
          style={{ color: "var(--text-secondary)" }}
        >
          Per-question performance
        </p>
        <div className="space-y-2">
          {data.question_stats.length === 0 && (
            <p className="text-small" style={{ color: "var(--text-muted)" }}>
              No questions configured.
            </p>
          )}
          {data.question_stats.map((q: QuestionStat) => {
            const isWeak = weakIds.has(q.question_id);
            const c = difficultyColor(q.difficulty);
            const pct = q.max_score > 0 ? (q.average_score / q.max_score) * 100 : 0;
            return (
              <div
                key={q.question_id}
                className="rounded-lg overflow-hidden"
                style={{
                  background: "var(--bg-surface)",
                  border: `0.5px solid ${isWeak ? "#FDDCAA" : "var(--border-default)"}`,
                }}
              >
                <div className="grid grid-cols-[28px_1fr_140px_120px_80px] items-center gap-3 px-3 py-3">
                  <span
                    className="font-mono text-micro shrink-0"
                    style={{ color: "var(--text-muted)" }}
                  >
                    Q{q.question_number}
                  </span>
                  <p className="text-body" style={{ color: "var(--text-primary)" }}>
                    {q.question_text}
                    {isWeak && (
                      <span
                        className="ml-2 inline-flex items-center gap-1 rounded-sm px-[6px] py-[1px] text-micro uppercase tracking-[0.4px]"
                        style={{ background: "#FFF4E0", color: "#9A5500", border: "0.5px solid #FDDCAA" }}
                      >
                        <AlertTriangle size={9} /> Weakest
                      </span>
                    )}
                  </p>
                  {/* Score bar */}
                  <div className="flex items-center gap-2">
                    <div
                      className="h-2 flex-1 rounded-full overflow-hidden"
                      style={{ background: "#EEF1F5" }}
                    >
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${pct}%`,
                          background: c.text,
                        }}
                      />
                    </div>
                    <span className="font-mono text-small" style={{ color: "var(--text-muted)" }}>
                      {pct.toFixed(0)}%
                    </span>
                  </div>
                  <span
                    className="rounded-sm px-2 py-[2px] text-center font-mono text-micro"
                    style={{ background: c.bg, color: c.text, border: `0.5px solid ${c.border}` }}
                  >
                    Difficulty {(q.difficulty * 100).toFixed(0)}
                  </span>
                  <span
                    className="font-mono text-small text-right"
                    style={{ color: "var(--text-secondary)" }}
                  >
                    {q.average_score.toFixed(1)} / {q.max_score}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Below-threshold students */}
      <div className="mt-8">
        <p
          className="mb-2 text-h3 uppercase tracking-[0.5px] font-semibold flex items-center gap-2"
          style={{ color: "var(--text-secondary)" }}
        >
          <Sparkles size={12} /> Students needing attention (&lt; {data.threshold_pct}%)
        </p>
        <div
          className="overflow-hidden rounded-lg"
          style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
        >
          <div
            className="grid grid-cols-[1fr_100px_120px_120px] px-3 py-2"
            style={{ background: "var(--bg-subtle)", borderBottom: "0.5px solid var(--border-default)" }}
          >
            {["Student", "Roll No.", "Score", ""].map((col, idx) => (
              <span
                key={`${col}-${idx}`}
                className="text-micro uppercase tracking-[0.4px]"
                style={{ color: "var(--text-muted)" }}
              >
                {col}
              </span>
            ))}
          </div>
          {data.students_below_threshold.length === 0 ? (
            <div className="py-10 text-center text-small" style={{ color: "var(--text-muted)" }}>
              All graded students are above the {data.threshold_pct}% threshold.
            </div>
          ) : (
            data.students_below_threshold.map((s, i) => (
              <div
                key={s.submission_id}
                className="grid grid-cols-[1fr_100px_120px_120px] items-center px-3 py-2"
                style={{
                  borderTop: i > 0 ? "0.5px solid var(--border-default)" : undefined,
                }}
              >
                <Link
                  href={`/students/${s.student_id}`}
                  className="text-body font-medium"
                  style={{ color: "var(--text-primary)" }}
                >
                  {s.student_name}
                </Link>
                <span className="font-mono text-small" style={{ color: "var(--text-muted)" }}>
                  {s.student_roll_number}
                </span>
                <span className="font-mono text-body font-semibold" style={{ color: "#8C1A1A" }}>
                  {Number(s.total_score).toFixed(1)}/{s.total_marks}
                </span>
                <Link
                  href={`/submissions/${s.submission_id}/review`}
                  className="rounded-md text-center px-3 text-small font-medium"
                  style={{
                    height: "28px",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    border: "0.5px solid var(--border-strong)",
                    color: "var(--text-primary)",
                  }}
                >
                  Open review
                </Link>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
