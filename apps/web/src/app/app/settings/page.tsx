"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, BookOpen, RefreshCw, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { api } from "@/lib/api";

type Integration = { name: string; status: string; configured: boolean; verified: boolean; required_env: string; capability: string };

export default function SettingsPage() {
  const [notice, setNotice] = useState("");
  const queryClient = useQueryClient();
  const integrations = useQuery({ queryKey: ["integrations"], queryFn: () => api<{ items: Integration[]; note: string }>("/api/v1/integrations") });
  const reset = useMutation({
    mutationFn: () => api<{ status: string; message: string }>("/api/v1/demo/reset", { method: "POST" }),
    onSuccess: async (data) => { setNotice(data.message); await queryClient.invalidateQueries(); },
    onError: (error) => setNotice((error as Error).message),
  });

  function resetDemo() {
    const confirmed = window.confirm("Reset the demo workspace and regenerate all synthetic records? This cannot be undone.");
    if (confirmed) reset.mutate();
  }

  return <div className="mx-auto max-w-[1040px] space-y-6">
    <div><div className="flex items-center gap-2 text-xs font-semibold text-[#635BFF]"><ShieldCheck size={14}/> WORKSPACE ADMINISTRATION</div><h1 className="mt-2 text-[27px] font-semibold tracking-tight">Settings</h1><p className="mt-1 text-sm muted">Workspace configuration, service status and safe demo controls.</p></div>
    {notice && <div role="status" className="rounded-xl border p-3 text-xs" style={{ borderColor: "var(--line)", background: "var(--surface)" }}>{notice}</div>}
    <section className="panel p-5"><div className="flex items-center gap-2"><BookOpen size={17} className="text-[#635BFF]"/><h2 className="text-sm font-semibold">Local setup</h2></div><p className="mt-2 text-xs leading-5 muted">Backend variables and integration credentials are configured through environment variables on the API host. Provider secrets are never entered into this browser UI.</p><div className="mt-4 flex flex-wrap gap-2"><Link href="/docs" className="btn-secondary text-xs">Open setup documentation</Link><Link href="/app/integrations" className="btn-secondary text-xs">View integrations</Link></div></section>
    <section className="panel overflow-hidden"><div className="border-b p-5" style={{ borderColor: "var(--line)" }}><h2 className="text-sm font-semibold">Integration configuration</h2><p className="mt-1 text-xs muted">A configured environment value is not the same as a verified provider connection.</p></div><div className="divide-y" style={{ borderColor: "var(--line)" }}>{integrations.data?.items.map((item) => <div key={item.name} className="flex flex-col justify-between gap-2 px-5 py-3 sm:flex-row sm:items-center"><div><div className="text-xs font-semibold">{item.name}</div><div className="mt-1 text-[10px] muted">{item.capability} · {item.required_env}</div></div><div className="flex items-center gap-2 text-[10px]"><span className={`h-1.5 w-1.5 rounded-full ${item.verified ? "bg-[#12B76A]" : item.configured ? "bg-[#F79009]" : "bg-slate-400"}`}/><span className="muted">{item.status}</span></div></div>)}{integrations.isLoading && <p className="p-5 text-xs muted">Loading integration status…</p>}</div></section>
    <section className="rounded-xl border p-5" style={{ borderColor: "#FECACA", background: "color-mix(in srgb, #FEF2F2 35%, var(--surface))" }}><div className="flex items-center gap-2 text-[#B42318]"><AlertTriangle size={17}/><h2 className="text-sm font-semibold">Reset synthetic demo workspace</h2></div><p className="mt-2 max-w-2xl text-xs leading-5 muted">This deletes demo activity, approvals, messages, tasks, meetings, deals, leads, contacts, companies, workflow receipts and uploaded demo documents, then regenerates the fixed synthetic dataset. It does not touch non-demo workspaces.</p><button onClick={resetDemo} disabled={reset.isPending} className="mt-4 inline-flex items-center gap-2 rounded-lg border border-[#FCA5A5] px-3 py-2 text-xs font-semibold text-[#B42318] disabled:opacity-50">{reset.isPending ? <RefreshCw size={13} className="animate-spin"/> : <RefreshCw size={13}/>} Reset demo workspace</button></section>
  </div>;
}
