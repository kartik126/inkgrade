/**
 * App sidebar — dark navy, theme-compliant navigation.
 */
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, BookOpen, Users, ClipboardCheck, KeyRound } from "lucide-react";

const navItems = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Assignments", href: "/assignments", icon: BookOpen },
  { label: "Students", href: "/students", icon: Users },
  { label: "Review Queue", href: "/review", icon: ClipboardCheck },
  { label: "Class Codes", href: "/class-codes", icon: KeyRound },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside
      className="flex h-full w-[220px] shrink-0 flex-col px-3 py-5"
      style={{ background: "#1B2A4A" }}
    >
      {/* Logo */}
      <div className="mb-6 px-2">
        <span
          className="text-sm font-bold tracking-[0.5px]"
          style={{ color: "#FFFFFF" }}
        >
          Grade<span style={{ color: "#1A7A55" }}>AI</span>
        </span>
      </div>

      {/* Section label */}
      <p
        className="mb-2 px-2 text-micro uppercase tracking-[0.4px]"
        style={{ color: "rgba(255,255,255,0.35)" }}
      >
        Menu
      </p>

      <nav className="flex flex-col gap-0.5">
        {navItems.map(({ label, href, icon: Icon }) => {
          const active = pathname === href || (href !== "/dashboard" && pathname.startsWith(href));
          return (
            <Link
              key={href}
              href={href}
              className="flex items-center gap-2.5 rounded-md px-2 py-2 transition-all"
              style={{
                fontSize: "13px",
                fontWeight: active ? 500 : 400,
                color: active ? "#FFFFFF" : "rgba(255,255,255,0.65)",
                background: active ? "rgba(255,255,255,0.10)" : "transparent",
              }}
              onMouseEnter={(e) => {
                if (!active) (e.currentTarget as HTMLElement).style.background = "rgba(255,255,255,0.06)";
              }}
              onMouseLeave={(e) => {
                if (!active) (e.currentTarget as HTMLElement).style.background = "transparent";
              }}
            >
              <Icon size={16} />
              {label}
            </Link>
          );
        })}
      </nav>

      <div
        className="mt-auto"
        style={{ borderTop: "0.5px solid rgba(255,255,255,0.12)", paddingTop: "12px" }}
      >
        <p className="px-2 text-micro" style={{ color: "rgba(255,255,255,0.35)" }}>
          GradeAI v0.1
        </p>
      </div>
    </aside>
  );
}
