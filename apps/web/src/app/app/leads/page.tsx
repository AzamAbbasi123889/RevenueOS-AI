"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { ArrowDownToLine, ArrowUpRight, FilePenLine, RefreshCw, Search, Target } from "lucide-react";
import Link from "next/link";
import { API_BASE, api, ensureWorkspace, requestHeaders } from "@/lib/api";

type Lead = { source_urls?: string[]; id: string; company: string; industry: string; country: string; contact_name: string | null; email: string | null; title: string | null; status: string; score: number; score_category: string; score_confidence: number; next_action: string; is_synthetic: boolean };

type Page = { items: Lead[]; total: number };

export default function LeadsPage() {
  const [q, setQ] = useState("");
  const [minScore, setMinScore] = useState("0");
  const [message, setMessage] = useState("");
  useEffect(() => {
    const search = new URLSearchParams(window.location.search).get("q");
    if (search) setQ(search);
  }, []);
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery({ queryKey: ["leads", q, minScore], queryFn: () => api<Page>(`/api/v1/leads?limit=250&q=${encodeURIComponent(q)}&min_score=${minScore}`) });
  const leads = data?.items ?? [];
  const counts = useMemo(() => ({ hot: leads.filter((x) => x.score >= 85).length, priority: leads.filter((x) => x.score >= 70 && x.score < 85).length }), [leads]);

  async function rescore(id: string) {
    try { await api(`/api/v1/leads/${id}/rescore`, { method: "POST" }); setMessage("Lead rescored using stored evidence."); await queryClient.invalidateQueries({ queryKey: ["leads"] }); }
    catch (e) { setMessage((e as Error).message); }
  }
  async function draft(id: string) {
    try { const result = await api<{ email: { recipient: string }; approval: { id: string } }>(`/api/v1/leads/${id}/draft-email`, { method: "POST" }); setMessage(`Draft created for ${result.email.recipient}. Approval ${result.approval.id.slice(0, 8)} is pending.`); await queryClient.invalidateQueries({ queryKey: ["approvals"] }); }
    catch (e) { setMessage((e as Error).message); }
  }
  async function exportCsv() {
    try { await ensureWorkspace(); const response = await fetch(`${API_BASE}/api/v1/export/leads.csv`, { headers: requestHeaders() }); if (!response.ok) throw new Error("Export failed"); const blob = await response.blob(); const url = URL.createObjectURL(blob); const a = document.createElement("a"); a.href = url; a.download = "revenueos-leads.csv"; a.click(); URL.revokeObjectURL(url); }
    catch (e) { setMessage((e as Error).message); }
  }

  return <div className="space-y-5">
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><div className="flex items-center gap-2 text-xs font-semibold text-[#635BFF]"><Target size={14}/> PROSPECTING</div><h1 className="mt-2 text-[27px] font-semibold tracking-tight">Lead Explorer</h1><p className="mt-1 text-sm muted">Review prospects, inspect scoring signals and prepare human-reviewed outreach.</p></div><div className="flex gap-2"><button onClick={() => void exportCsv()} className="btn-secondary flex items-center gap-2 text-xs"><ArrowDownToLine size={14}/> Export CSV</button><Link href="/app/command" className="btn-primary flex items-center gap-2 text-xs">Find leads <ArrowUpRight size={14}/></Link></div></div>
    <div className="grid grid-cols-3 gap-3"><Summary label="Visible leads" value={data?.total ?? 0}/><Summary label="Hot" value={counts.hot}/><Summary label="High priority" value={counts.priority}/></div>
    {message && <div className="flex items-center justify-between rounded-lg border px-3 py-2 text-xs" style={{ borderColor: "var(--line)", background: "var(--surface)" }}><span>{message}</span><button onClick={() => setMessage("")} className="muted">Dismiss</button></div>}
    <section className="panel overflow-hidden"><div className="flex flex-col gap-3 border-b p-4 sm:flex-row sm:items-center" style={{ borderColor: "var(--line)" }}><div className="relative flex-1"><Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 muted"/><input className="input pl-9 text-xs" placeholder="Search company, contact or email..." value={q} onChange={(e) => setQ(e.target.value)}/></div><select className="input w-full text-xs sm:w-48" value={minScore} onChange={(e) => setMinScore(e.target.value)}><option value="0">All lead scores</option><option value="30">30+ Â· Low priority+</option><option value="50">50+ Â· Warm+</option><option value="70">70+ Â· High priority+</option><option value="85">85+ Â· Hot</option></select><button onClick={() => void queryClient.invalidateQueries({ queryKey: ["leads"] })} className="btn-secondary flex items-center justify-center gap-2 text-xs"><RefreshCw size={13}/> Refresh</button></div>
      {error && <div className="p-5 text-sm text-[#F04438]">{(error as Error).message}</div>}
      <div className="table-wrap rounded-none border-0"><table className="data-table"><thead><tr><th>Company / Contact</th><th>Location</th><th>Score</th><th>CRM Stage</th><th>Next action</th><th>Actions</th></tr></thead><tbody>{isLoading ? Array.from({length:7}).map((_,i)=><tr key={i}><td colSpan={6}><div className="h-4 animate-pulse rounded bg-[var(--surface-2)]"/></td></tr>) : leads.map((lead) => <tr key={lead.id}>
        <td><div className="font-semibold">{lead.company} {!lead.is_synthetic && lead.source_urls?.[0]?.startsWith("https://") && <a className="underline" href={lead.source_urls[0]} target="_blank" rel="noreferrer">Source</a>}</div><div className="mt-1 text-[11px] muted">{lead.contact_name ?? "Contact not linked"} Â· {lead.email ?? "No email"}</div></td>
        <td><div>{lead.country}</div><div className="mt-1 text-[10px] muted">{lead.industry}</div></td>
        <td><div className="flex items-center gap-2"><span className="text-sm font-bold kpi">{lead.score}</span><span className={`rounded-full px-2 py-1 text-[9px] font-semibold ${lead.score >= 85 ? "bg-emerald-50 text-emerald-700" : lead.score >= 70 ? "bg-violet-50 text-violet-700" : lead.score >= 50 ? "bg-amber-50 text-amber-700" : "bg-slate-100 text-slate-600"}`}>{lead.score_category}</span></div><div className="mt-1 text-[9px] muted">{Math.round(lead.score_confidence*100)}% evidence coverage</div></td>
        <td><span className="rounded-full border px-2 py-1 text-[10px]" style={{ borderColor: "var(--line)" }}>{lead.status}</span></td>
        <td className="max-w-[180px] text-[11px] muted">{lead.next_action}</td>
        <td><div className="flex items-center gap-1"><button title="Rescore lead" onClick={() => void rescore(lead.id)} className="rounded-md p-2 muted hover:bg-[var(--surface-2)]"><RefreshCw size={14}/></button><button title="Create email draft" onClick={() => void draft(lead.id)} disabled={!lead.email} className="rounded-md p-2 text-[#635BFF] hover:bg-[#635BFF]/10 disabled:opacity-30"><FilePenLine size={14}/></button></div></td>
      </tr>)}{!isLoading && leads.length === 0 && <tr><td colSpan={6} className="py-12 text-center text-xs muted">No leads match these filters. Try a broader search.</td></tr>}</tbody></table></div>
      <div className="flex items-center justify-between border-t px-4 py-3 text-[10px] muted" style={{ borderColor: "var(--line)" }}><span>Showing {leads.length} of {data?.total ?? 0} leads</span><span>Deterministic score Â· Synthetic data label stored in record</span></div>
    </section>
  </div>;
}

function Summary({ label, value }: { label: string; value: number }) { return <div className="panel p-4"><div className="text-[10px] muted">{label}</div><div className="mt-1 text-2xl font-semibold kpi">{value.toLocaleString()}</div></div>; }
