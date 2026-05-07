/**
 * Student-portal shell. Mobile-first — full-bleed on phone, max-width container
 * on tablet/desktop. Hydrates the student store from /api/student/me on every
 * load and provides a thin top bar with name + logout.
 */
"use client";

import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import { studentAuthApi } from "@/lib/api";
import { useStudentStore } from "@/store/student";

export default function StudentLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { student, setStudent, setLoading, logout } = useStudentStore();
  const onLogin = pathname.startsWith("/student/login");

  useEffect(() => {
    if (onLogin) {
      setLoading(false);
      return;
    }
    let cancelled = false;
    studentAuthApi
      .me()
      .then((res) => {
        if (!cancelled) setStudent(res.data);
      })
      .catch(() => {
        if (!cancelled) setStudent(null);
      });
    return () => {
      cancelled = true;
    };
  }, [onLogin, setStudent, setLoading]);

  const handleLogout = async () => {
    try {
      await studentAuthApi.logout();
    } catch {
      // ignore
    }
    logout();
    router.push("/student/login");
  };

  if (onLogin) {
    return (
      <div className="flex min-h-screen items-center justify-center px-4" style={{ background: "var(--bg-page)" }}>
        {children}
      </div>
    );
  }

  return (
    <div className="min-h-screen" style={{ background: "var(--bg-page)" }}>
      <header
        className="sticky top-0 z-10"
        style={{ background: "var(--bg-surface)", borderBottom: "0.5px solid var(--border-default)" }}
      >
        <div className="mx-auto flex max-w-[720px] items-center justify-between px-4 py-3">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full" style={{ background: "#1B2A4A" }} />
            <span className="text-sm font-bold tracking-[0.5px]" style={{ color: "#1B2A4A" }}>
              Grade<span style={{ color: "#1A7A55" }}>AI</span>
            </span>
          </div>
          {student && (
            <div className="flex items-center gap-3">
              <div className="text-right leading-tight">
                <p className="text-small font-medium" style={{ color: "var(--text-primary)" }}>
                  {student.name}
                </p>
                <p className="text-micro" style={{ color: "var(--text-muted)" }}>
                  Class {student.class_name} · {student.section} · Roll {student.roll_number}
                </p>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-md px-2.5 py-1 text-micro uppercase tracking-[0.4px]"
                style={{
                  border: "0.5px solid var(--border-default)",
                  color: "var(--text-muted)",
                  background: "var(--bg-surface)",
                }}
              >
                Sign out
              </button>
            </div>
          )}
        </div>
      </header>
      <main className="mx-auto max-w-[720px] px-4 py-5">{children}</main>
    </div>
  );
}
