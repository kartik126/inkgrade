/**
 * Students list page — add individual students or bulk import via CSV.
 */
"use client";

import { useState, useRef } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Plus, Upload, Users, X } from "lucide-react";
import Link from "next/link";
import { studentsApi, Student } from "@/lib/api";

// ── Add student form ──────────────────────────────────────────────────────────

const schema = z.object({
  name: z.string().min(1, "Required"),
  roll_number: z.string().min(1, "Required"),
  class_name: z.string().min(1, "Required"),
  section: z.string().min(1, "Required"),
});
type FormData = z.infer<typeof schema>;

const CLASS_OPTIONS = Array.from({ length: 12 }, (_, i) => String(i + 1));
const SECTION_OPTIONS = ["A", "B", "C", "D", "E", "F"];

const fieldStyle = (hasError?: boolean): React.CSSProperties => ({
  height: "32px",
  background: "var(--bg-surface)",
  border: `0.5px solid ${hasError ? "#8C1A1A" : "var(--border-strong)"}`,
  color: "var(--text-primary)",
  borderRadius: "6px",
  padding: "0 10px",
  fontSize: "14px",
  outline: "none",
  width: "100%",
  appearance: "none" as const,
});

function AddStudentPanel({ onClose }: { onClose: () => void }) {
  const qc = useQueryClient();
  const { register, handleSubmit, formState: { errors }, reset } = useForm<FormData>({
    resolver: zodResolver(schema),
  });

  const mutation = useMutation({
    mutationFn: (data: FormData) => studentsApi.create(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["students"] });
      reset();
      onClose();
    },
  });

  return (
    <div
      className="rounded-lg p-4"
      style={{ background: "var(--bg-subtle)", border: "0.5px solid var(--border-default)" }}
    >
      <div className="flex items-center justify-between mb-3">
        <p className="text-h3 uppercase tracking-[0.5px] font-semibold" style={{ color: "var(--text-secondary)" }}>
          Add student
        </p>
        <button onClick={onClose} style={{ color: "var(--text-muted)" }}>
          <X size={14} />
        </button>
      </div>

      <form onSubmit={handleSubmit((d) => mutation.mutate(d))} noValidate>
        <div className="grid grid-cols-2 gap-3 mb-3">
          {/* Name */}
          <div>
            <label className="block text-[13px] font-medium mb-[5px]" style={{ color: "var(--text-primary)" }}>
              Full name
            </label>
            <input
              type="text"
              placeholder="Jane Doe"
              {...register("name")}
              style={fieldStyle(!!errors.name)}
            />
            {errors.name && <p className="mt-1 text-small" style={{ color: "#8C1A1A" }}>{errors.name.message}</p>}
          </div>

          {/* Roll number */}
          <div>
            <label className="block text-[13px] font-medium mb-[5px]" style={{ color: "var(--text-primary)" }}>
              Roll number
            </label>
            <input
              type="text"
              placeholder="A-101"
              {...register("roll_number")}
              style={fieldStyle(!!errors.roll_number)}
            />
            {errors.roll_number && <p className="mt-1 text-small" style={{ color: "#8C1A1A" }}>{errors.roll_number.message}</p>}
          </div>

          {/* Class dropdown */}
          <div>
            <label className="block text-[13px] font-medium mb-[5px]" style={{ color: "var(--text-primary)" }}>
              Class
            </label>
            <select {...register("class_name")} style={fieldStyle(!!errors.class_name)}>
              <option value="">Select class</option>
              {CLASS_OPTIONS.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
            {errors.class_name && <p className="mt-1 text-small" style={{ color: "#8C1A1A" }}>{errors.class_name.message}</p>}
          </div>

          {/* Section dropdown */}
          <div>
            <label className="block text-[13px] font-medium mb-[5px]" style={{ color: "var(--text-primary)" }}>
              Section
            </label>
            <select {...register("section")} style={fieldStyle(!!errors.section)}>
              <option value="">Select section</option>
              {SECTION_OPTIONS.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
            {errors.section && <p className="mt-1 text-small" style={{ color: "#8C1A1A" }}>{errors.section.message}</p>}
          </div>
        </div>

        {mutation.isError && (
          <p className="mb-3 text-small" style={{ color: "#8C1A1A" }}>Failed to add student.</p>
        )}

        <div className="flex gap-2">
          <button
            type="submit"
            disabled={mutation.isPending}
            className="rounded-md px-3 text-small font-medium text-white"
            style={{ height: "32px", background: "#1B2A4A", opacity: mutation.isPending ? 0.6 : 1 }}
          >
            {mutation.isPending ? "Adding…" : "Add student"}
          </button>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md px-3 text-small font-medium"
            style={{ height: "32px", border: "0.5px solid var(--border-strong)", color: "var(--text-primary)" }}
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}

// ── Bulk import ───────────────────────────────────────────────────────────────

function BulkImportPanel({ onClose }: { onClose: () => void }) {
  const qc = useQueryClient();
  const fileRef = useRef<HTMLInputElement>(null);
  const [result, setResult] = useState<{ created: number; errors: string[] } | null>(null);

  const mutation = useMutation({
    mutationFn: (file: File) => studentsApi.bulkImport(file),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["students"] });
      setResult(res.data);
    },
  });

  return (
    <div
      className="rounded-lg p-4"
      style={{ background: "var(--bg-subtle)", border: "0.5px solid var(--border-default)" }}
    >
      <div className="flex items-center justify-between mb-3">
        <p className="text-h3 uppercase tracking-[0.5px] font-semibold" style={{ color: "var(--text-secondary)" }}>
          Bulk import CSV
        </p>
        <button onClick={onClose} style={{ color: "var(--text-muted)" }}>
          <X size={14} />
        </button>
      </div>

      <p className="mb-3 text-small" style={{ color: "var(--text-muted)" }}>
        CSV must have columns: <span style={{ fontFamily: "monospace" }}>name, roll_number, class_name, section</span>
      </p>

      {!result ? (
        <>
          <input
            ref={fileRef}
            type="file"
            accept=".csv"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) mutation.mutate(f);
            }}
          />
          <div className="flex gap-2">
            <button
              onClick={() => fileRef.current?.click()}
              disabled={mutation.isPending}
              className="flex items-center gap-2 rounded-md px-3 text-small font-medium text-white"
              style={{ height: "32px", background: "#1B2A4A", opacity: mutation.isPending ? 0.6 : 1 }}
            >
              <Upload size={12} />
              {mutation.isPending ? "Importing…" : "Choose CSV file"}
            </button>
            <button
              onClick={onClose}
              className="rounded-md px-3 text-small font-medium"
              style={{ height: "32px", border: "0.5px solid var(--border-strong)", color: "var(--text-primary)" }}
            >
              Cancel
            </button>
          </div>
        </>
      ) : (
        <div>
          <p className="text-small mb-1" style={{ color: "#1A6640" }}>
            {result.created} student{result.created !== 1 ? "s" : ""} imported.
          </p>
          {result.errors.length > 0 && (
            <div className="mt-2">
              <p className="text-small mb-1" style={{ color: "#8C1A1A" }}>{result.errors.length} rows skipped:</p>
              {result.errors.map((e, i) => (
                <p key={i} className="text-small font-mono" style={{ color: "#8C1A1A" }}>{e}</p>
              ))}
            </div>
          )}
          <button
            onClick={onClose}
            className="mt-3 rounded-md px-3 text-small font-medium text-white"
            style={{ height: "32px", background: "#1B2A4A" }}
          >
            Done
          </button>
        </div>
      )}
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────

type Panel = "none" | "add" | "import";

function initials(name: string) {
  return name.split(" ").map((w) => w[0]).slice(0, 2).join("").toUpperCase();
}

export default function StudentsPage() {
  const [panel, setPanel] = useState<Panel>("none");
  const { data, isLoading } = useQuery({
    queryKey: ["students"],
    queryFn: () => studentsApi.list().then((r) => r.data),
  });

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>Students</h1>
          <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
            {data ? `${data.total} student${data.total !== 1 ? "s" : ""}` : ""}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setPanel(panel === "import" ? "none" : "import")}
            className="flex items-center gap-2 rounded-md px-3 text-small font-medium transition-all"
            style={{ height: "36px", border: "0.5px solid var(--border-strong)", color: "var(--text-primary)" }}
          >
            <Upload size={13} /> Import CSV
          </button>
          <button
            onClick={() => setPanel(panel === "add" ? "none" : "add")}
            className="flex items-center gap-2 rounded-md px-4 text-body font-medium text-white transition-all"
            style={{ height: "36px", background: "#1B2A4A" }}
          >
            <Plus size={14} /> Add student
          </button>
        </div>
      </div>

      {/* Inline panels */}
      {panel === "add" && (
        <div className="mb-4 max-w-[640px]">
          <AddStudentPanel onClose={() => setPanel("none")} />
        </div>
      )}
      {panel === "import" && (
        <div className="mb-4 max-w-[480px]">
          <BulkImportPanel onClose={() => setPanel("none")} />
        </div>
      )}

      {/* Table */}
      <div
        className="overflow-hidden rounded-lg"
        style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
      >
        <div
          className="grid grid-cols-[40px_1fr_120px_80px_80px] px-3 py-2"
          style={{ background: "var(--bg-subtle)", borderBottom: "0.5px solid var(--border-default)" }}
        >
          {["", "Name", "Class", "Section", "Roll No."].map((col) => (
            <span key={col} className="text-micro uppercase tracking-[0.4px]" style={{ color: "var(--text-muted)" }}>
              {col}
            </span>
          ))}
        </div>

        {isLoading && (
          <div className="py-8 text-center text-small" style={{ color: "var(--text-muted)" }}>Loading…</div>
        )}

        {data && data.items.length === 0 && (
          <div className="flex flex-col items-center gap-3 py-16">
            <Users size={32} style={{ color: "var(--text-muted)" }} />
            <p className="text-body" style={{ color: "var(--text-muted)" }}>
              No students yet. Add one above or import a CSV.
            </p>
          </div>
        )}

        {data?.items.map((s: Student, i: number) => (
          <Link
            key={s.id}
            href={`/students/${s.id}`}
            className="grid grid-cols-[40px_1fr_120px_80px_80px] items-center px-3 transition-all"
            style={{
              paddingTop: "7px",
              paddingBottom: "7px",
              borderTop: i > 0 ? "0.5px solid var(--border-default)" : undefined,
            }}
          >
            {/* Avatar */}
            <div
              className="flex h-7 w-7 items-center justify-center rounded-full text-micro font-semibold"
              style={{ background: "#EEF3FA", color: "#1B2A4A" }}
            >
              {initials(s.name)}
            </div>
            <span className="text-body font-medium" style={{ color: "var(--text-primary)" }}>{s.name}</span>
            <span className="text-body" style={{ color: "var(--text-secondary)" }}>{s.class_name}</span>
            <span className="text-body" style={{ color: "var(--text-secondary)" }}>{s.section}</span>
            <span className="font-mono text-small" style={{ color: "var(--text-muted)" }}>{s.roll_number}</span>
          </Link>
        ))}
      </div>
    </div>
  );
}
