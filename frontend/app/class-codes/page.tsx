/**
 * Teacher view: list of class login codes (one per class+section). Teacher can
 * generate a new (class, section) code or rotate an existing one. Students log
 * in to /student/login with these codes.
 */
"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, RefreshCw, Copy, Check } from "lucide-react";

import { classCodesApi, type ClassCode } from "@/lib/api";

const CLASS_OPTIONS = Array.from({ length: 12 }, (_, i) => String(i + 1));
const SECTION_OPTIONS = ["A", "B", "C", "D", "E", "F"];

export default function ClassCodesPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ["class-codes"],
    queryFn: () => classCodesApi.list().then((r) => r.data),
  });

  const [className, setClassName] = useState("1");
  const [section, setSection] = useState("A");
  const [error, setError] = useState<string | null>(null);

  const upsertMutation = useMutation({
    mutationFn: () => classCodesApi.upsert(className, section),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["class-codes"] });
      setError(null);
    },
    onError: (err: unknown) => {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Could not generate code.";
      setError(msg);
    },
  });

  const regenMutation = useMutation({
    mutationFn: ({ class_name, section }: { class_name: string; section: string }) =>
      classCodesApi.regenerate(class_name, section),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["class-codes"] }),
  });

  return (
    <div className="max-w-[900px]">
      <div className="flex items-center gap-2">
        <KeyRound size={18} style={{ color: "#1B2A4A" }} />
        <h1 className="text-h1 font-bold" style={{ color: "var(--text-primary)" }}>
          Class codes
        </h1>
      </div>
      <p className="mt-1 text-small" style={{ color: "var(--text-muted)" }}>
        Share these codes with students so they can log in to the student portal with their
        roll number. Rotate a code to invalidate previous logins.
      </p>

      {/* Generate */}
      <div
        className="mt-5 rounded-lg p-4"
        style={{ background: "var(--bg-subtle)", border: "0.5px solid var(--border-default)" }}
      >
        <p
          className="mb-3 text-h3 uppercase tracking-[0.5px] font-semibold"
          style={{ color: "var(--text-secondary)" }}
        >
          Generate code
        </p>
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <label className="block text-[13px] font-medium mb-1" style={{ color: "var(--text-primary)" }}>
              Class
            </label>
            <select
              value={className}
              onChange={(e) => setClassName(e.target.value)}
              className="rounded-md px-3 py-1.5 text-small"
              style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-strong)", color: "var(--text-primary)" }}
            >
              {CLASS_OPTIONS.map((c) => (
                <option key={c} value={c}>
                  Class {c}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[13px] font-medium mb-1" style={{ color: "var(--text-primary)" }}>
              Section
            </label>
            <select
              value={section}
              onChange={(e) => setSection(e.target.value)}
              className="rounded-md px-3 py-1.5 text-small"
              style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-strong)", color: "var(--text-primary)" }}
            >
              {SECTION_OPTIONS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <button
            type="button"
            disabled={upsertMutation.isPending}
            onClick={() => upsertMutation.mutate()}
            className="rounded-md px-3 py-1.5 text-small font-medium"
            style={{ background: "#1B2A4A", color: "#FFFFFF", opacity: upsertMutation.isPending ? 0.6 : 1 }}
          >
            {upsertMutation.isPending ? "Working…" : "Get or create code"}
          </button>
        </div>
        {error && (
          <p className="mt-2 text-micro" style={{ color: "#8C1A1A" }}>
            {error}
          </p>
        )}
      </div>

      {/* List */}
      <p
        className="mt-6 mb-2 text-h3 uppercase tracking-[0.5px] font-semibold"
        style={{ color: "var(--text-secondary)" }}
      >
        Existing codes
      </p>
      {isLoading ? (
        <p className="text-small" style={{ color: "var(--text-muted)" }}>
          Loading…
        </p>
      ) : data?.length === 0 ? (
        <div
          className="rounded-lg p-8 text-center"
          style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
        >
          <p className="text-small" style={{ color: "var(--text-muted)" }}>
            No class codes yet. Generate one above.
          </p>
        </div>
      ) : (
        <div
          className="overflow-hidden rounded-lg"
          style={{ background: "var(--bg-surface)", border: "0.5px solid var(--border-default)" }}
        >
          <div
            className="grid grid-cols-[120px_120px_1fr_140px] px-3 py-2"
            style={{ background: "var(--bg-subtle)", borderBottom: "0.5px solid var(--border-default)" }}
          >
            {["Class", "Section", "Code", ""].map((label, i) => (
              <span
                key={`${label}-${i}`}
                className="text-micro uppercase tracking-[0.4px]"
                style={{ color: "var(--text-muted)" }}
              >
                {label}
              </span>
            ))}
          </div>
          {data?.map((row, idx) => (
            <CodeRow
              key={row.id}
              row={row}
              isFirst={idx === 0}
              onRegenerate={() => regenMutation.mutate({ class_name: row.class_name, section: row.section })}
              isRegenerating={regenMutation.isPending}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function CodeRow({
  row,
  isFirst,
  onRegenerate,
  isRegenerating,
}: {
  row: ClassCode;
  isFirst: boolean;
  onRegenerate: () => void;
  isRegenerating: boolean;
}) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(row.code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // ignore
    }
  };

  return (
    <div
      className="grid grid-cols-[120px_120px_1fr_140px] items-center px-3 py-2.5"
      style={{ borderTop: isFirst ? undefined : "0.5px solid var(--border-default)" }}
    >
      <span className="text-small" style={{ color: "var(--text-primary)" }}>
        Class {row.class_name}
      </span>
      <span className="text-small" style={{ color: "var(--text-secondary)" }}>
        {row.section}
      </span>
      <button
        type="button"
        onClick={copy}
        className="inline-flex items-center gap-2 rounded-md px-2 py-1 font-mono text-body font-bold tracking-[2px] w-fit"
        style={{
          color: "#1B2A4A",
          background: "var(--bg-subtle)",
          border: "0.5px solid var(--border-default)",
        }}
        title="Copy code"
      >
        {row.code}
        {copied ? <Check size={12} style={{ color: "#1A6640" }} /> : <Copy size={12} style={{ color: "var(--text-muted)" }} />}
      </button>
      <button
        type="button"
        disabled={isRegenerating}
        onClick={onRegenerate}
        className="inline-flex items-center justify-center gap-1.5 rounded-md px-2.5 py-1 text-micro uppercase tracking-[0.4px] w-fit ml-auto"
        style={{
          background: "var(--bg-surface)",
          color: "var(--text-muted)",
          border: "0.5px solid var(--border-default)",
          opacity: isRegenerating ? 0.6 : 1,
        }}
      >
        <RefreshCw size={12} /> Rotate
      </button>
    </div>
  );
}
