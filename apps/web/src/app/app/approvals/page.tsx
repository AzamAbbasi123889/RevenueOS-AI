"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Check, Eye, FileText, ShieldCheck, X } from "lucide-react";
import { api } from "@/lib/api";

type Approval = { id: string; action_type: string; title: string; description: string; proposed_action: Record<string, unknown>; action_hash: string; status: string; risk_level: string; estimated_cost: number; created_at: string };

export default function ApprovalsPage() {
  const [filter, setFilter] = useState("Pending");
  const [matches, setMatches] = useState<string[]>([]);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [selected, setSelected] = useState<Approval | null>(null);
  const qc = useQueryClient();
  const { data, isLoading, error } = useQuery({ queryKey: ["approvals", filter], queryFn: () => api<{items: Approval[]; total: number}>(`/api/v1/approvals?status_filter=${filter || ""}`) });

  async function decide(item: Approval, decision: "approve" | "reject") {
    setMatches([]); setBusy(item.id); setNotice("");
    try {
      const result = await api<{approval: Approval; result: unknown}>(`/api/v1/approvals/${item.id}/decision`, { method: "POST", body: JSON.stringify({ decision, action_hash: item.action_hash, note: decision === "approve" ? "Approved in workspace" : "Rejected in workspace" }) });
      const detail = result.result && typeof result.result === "object" && "delivery" in result.result ? ` Delivery: ${(result.result as {delivery: string}).delivery}.` : "";
      if (result.result && typeof result.result === "object" && "lead_ids" in result.result) {
        const research = result.result as { lead_ids: string[]; existing_leads_rescored: number; synthetic_records: number };
        const leads = await Promise.all(research.lead_ids.map(id =>
          api<{company: string}>(`/api/v1/leads/${id}`).catch(() => null)
        ));
        setMatches(leads.flatMap(lead => lead ? [lead.company] : []));
        setNotice(`Matched ${research.lead_ids.length} companies. Rescored ${research.existing_leads_rescored} existing leads. Demo records: ${research.synthetic_records}.`);
        await qc.invalidateQueries({ queryKey: ["leads"] });
      } else setNotice(`${result.approval.status}: ${item.title}.${detail}`);
      setSelected(null);
      await qc.invalidateQueries({ queryKey: ["approvals"] });
      await qc.invalidateQueries({ queryKey: ["dashboard"] });
    } catch (e) { setNotice((e as Error).message); }
    finally { setBusy(null); }
  }

  return <div className="space-y-5">
    <div><div className="flex items-center gap-2 text-xs font-semibold text-[#635BFF]"><ShieldCheck size={14}/> GOVERNANCE</div><h1 className="mt-2 text-[27px] font-semibold tracking-tight">Approval Center</h1><p className="mt-1 text-sm muted">Review the exact action an agent or workflow is requesting before it changes records or sends communication.</p></div>
    <div className="flex flex-wrap items-center justify-between gap-3"><div className="flex gap-2">{["Pending", "Approved", "Rejected", "Cancelled", ""].map((s) => <button key={s || "all"} onClick={() => setFilter(s)} className={`rounded-full border px-3 py-1.5 text-xs ${filter === s ? "border-[#635BFF] bg-[#635BFF]/10 font-semibold text-[#635BFF]" : "muted"}`} style={filter === s ? {} : { borderColor: "var(--line)" }}>{s || "All"}</button>)}</div><span className="text-xs muted">{data?.total ?? 0} requests</span></div>
    {notice && <div className="flex items-center justify-between rounded-lg border px-3 py-2.5 text-xs" style={{ borderColor: "var(--line)", background: "var(--surface)" }}><div>{notice}<div className="flex flex-wrap gap-3">{matches.map(name => <a key={name} className="underline" href={`/app/leads?q=${encodeURIComponent(name)}`}>{name}</a>)}</div></div><button onClick={() => setNotice("")} className="muted">Dismiss</button></div>}
    {error && <div className="panel p-4 text-sm text-[#F04438]">{(error as Error).message}</div>}
    <div className="space-y-3">{isLoading ? Array.from({length:3}).map((_,i)=><div key={i} className="panel h-28 animate-pulse"/>) : data?.items.map((item) => <article key={item.id} className="panel p-4 sm:p-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start"><div className="flex gap-3"><div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#635BFF]/10 text-[#635BFF]"><FileText size={17}/></div><div><div className="flex flex-wrap items-center gap-2"><h2 className="text-sm font-semibold">{item.title}</h2><span className={`rounded-full px-2 py-0.5 text-[9px] font-bold ${item.status === "Pending" ? "bg-amber-50 text-amber-700" : item.status === "Approved" ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-600"}`}>{item.status}</span></div><p className="mt-1 text-xs leading-5 muted">{item.description}</p><div className="mt-2 flex flex-wrap gap-3 text-[10px] muted"><span>{item.action_type.replaceAll("_", " ")}</span><span>Risk: {item.risk_level}</span><span>Est. cost: ${item.estimated_cost.toFixed(2)}</span><span>{new Date(item.created_at).toLocaleString()}</span></div></div></div>
        <div className="flex items-center gap-2 sm:shrink-0"><button onClick={() => setSelected(item)} className="btn-secondary flex items-center gap-1.5 text-xs"><Eye size={13}/> Inspect</button>{item.status === "Pending" && <><button disabled={busy === item.id} onClick={() => void decide(item,"reject")} className="rounded-lg border px-3 py-2 text-xs font-semibold text-[#F04438] disabled:opacity-40" style={{ borderColor: "var(--line)" }}><X size={13} className="mr-1 inline"/>Reject</button><button disabled={busy === item.id} onClick={() => void decide(item,"approve")} className="btn-primary flex items-center gap-1.5 text-xs disabled:opacity-40"><Check size={13}/>{busy === item.id ? "Working..." : "Approve"}</button></>}</div>
      </div>
    </article>)}
    {!isLoading && (data?.items.length ?? 0) === 0 && <div className="panel flex flex-col items-center p-12 text-center"><div className="flex h-12 w-12 items-center justify-center rounded-full bg-emerald-50 text-[#12B76A]"><Check size={22}/></div><h2 className="mt-3 text-sm font-semibold">Nothing needs review</h2><p className="mt-1 text-xs muted">New campaign, research and bulk actions will appear here before execution.</p></div>}</div>
    {selected && <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" onClick={() => setSelected(null)}><div className="w-full max-w-[660px] rounded-2xl border p-5 shadow-2xl" style={{ background: "var(--surface)", borderColor: "var(--line)" }} onClick={(e)=>e.stopPropagation()}><div className="flex items-center justify-between"><div className="text-sm font-semibold">Proposed action</div><button onClick={() => setSelected(null)}><X size={17}/></button></div><p className="mt-2 text-xs muted">{selected.title}</p><pre className="mt-4 max-h-[360px] overflow-auto rounded-xl p-4 text-[11px] leading-5" style={{ background: "var(--surface-2)" }}>{JSON.stringify(selected.proposed_action, null, 2)}</pre><div className="mt-3 break-all text-[10px] muted">Approval fingerprint · {selected.action_hash}</div><div className="mt-4 flex justify-end gap-2"><button onClick={() => setSelected(null)} className="btn-secondary text-xs">Close</button>{selected.status === "Pending" && <button onClick={() => void decide(selected,"approve")} className="btn-primary text-xs">Approve exact action</button>}</div></div></div>}
  </div>;
}
