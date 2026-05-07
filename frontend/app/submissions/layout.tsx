import { Sidebar } from "@/components/dashboard/Sidebar";

export default function SubmissionsLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex h-screen overflow-hidden" style={{ background: "var(--bg-page)" }}>
      <Sidebar />
      <div className="flex flex-1 flex-col overflow-y-auto">
        <main className="flex-1 px-6 py-6">{children}</main>
      </div>
    </div>
  );
}
