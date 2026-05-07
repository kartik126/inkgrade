/**
 * Assignments list page — shows all teacher assignments with status badges.
 */
"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { Plus, BookOpen } from "lucide-react";
import { assignmentsApi, Assignment, AssignmentStatus } from "@/lib/api";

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

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

export default function AssignmentsPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["assignments"],
    queryFn: () => assignmentsApi.list().then((r) => r.data),
  });

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
            Assignments
          </h1>
          <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
            {data ? `${data.total} assignment${data.total !== 1 ? "s" : ""}` : ""}
          </p>
        </div>
        <Link
          href="/assignments/new"
          className="flex items-center gap-2 rounded-md px-4 text-body font-medium text-white transition-all"
          style={{ height: "36px", background: "#1B2A4A" }}
          onMouseEnter={(e) => ((e.currentTarget as HTMLElement).style.background = "#0F1E38")}
          onMouseLeave={(e) => ((e.currentTarget as HTMLElement).style.background = "#1B2A4A")}
        >
          <Plus size={14} />
          New assignment
        </Link>
      </div>

      {/* Table */}
      <div
        className="mt-6 overflow-hidden rounded-lg"
        style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
      >
        {/* Table header */}
        <div
          className="grid grid-cols-[1fr_120px_80px_100px_100px] px-3 py-2"
          style={{ background: "var(--bg-subtle)", borderBottom: "0.5px solid var(--border-default)" }}
        >
          {["Title", "Subject", "Marks", "Status", "Created"].map((col) => (
            <span key={col} className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
              {col}
            </span>
          ))}
        </div>

        {isLoading && (
          <div className="px-3 py-8 text-center text-small" style={{ color: "var(--text-muted)" }}>
            Loading…
          </div>
        )}

        {isError && (
          <div className="px-3 py-8 text-center text-small" style={{ color: "#8C1A1A" }}>
            Failed to load assignments.
          </div>
        )}

        {data && data.items.length === 0 && (
          <div className="flex flex-col items-center justify-center gap-3 py-16">
            <BookOpen size={32} style={{ color: "var(--text-muted)" }} />
            <p className="text-body" style={{ color: "var(--text-muted)" }}>
              No assignments yet.{" "}
              <Link href="/assignments/new" style={{ color: "#1B2A4A", fontWeight: 500 }}>
                Create your first one.
              </Link>
            </p>
          </div>
        )}

        {data && data.items.map((a: Assignment, i: number) => (
          <Link
            key={a.id}
            href={`/assignments/${a.id}`}
            className="grid grid-cols-[1fr_120px_80px_100px_100px] items-center px-3 transition-all"
            style={{
              paddingTop: "7px",
              paddingBottom: "7px",
              borderTop: i > 0 ? "0.5px solid var(--border-default)" : undefined,
            }}
            onMouseEnter={(e) => ((e.currentTarget as HTMLElement).style.background = "var(--bg-hover)")}
            onMouseLeave={(e) => ((e.currentTarget as HTMLElement).style.background = "transparent")}
          >
            <span className="text-body font-medium" style={{ color: "var(--text-primary)" }}>
              {a.title}
            </span>
            <span className="text-body" style={{ color: "var(--text-secondary)" }}>
              {a.subject}
            </span>
            <span className="font-mono text-body font-semibold" style={{ color: "var(--text-primary)" }}>
              {a.total_marks}
            </span>
            <span>
              <StatusBadge status={a.status} />
            </span>
            <span className="text-small" style={{ color: "var(--text-muted)" }}>
              {formatDate(a.created_at)}
            </span>
          </Link>
        ))}
      </div>
    </div>
  );
}
