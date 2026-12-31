import { AppShell } from "@/components/app-shell";

export default function ApplicationLayout({ children }: { children: React.ReactNode }) {
  return <AppShell>
    {process.env.NEXT_PUBLIC_API_BASE_URL === "/backend" && (
      <p className="mb-4 text-sm muted">Your workspace is saved in this browser. Start a search in Command Center to add leads.</p>
    )}
    {children}
  </AppShell>;
}
