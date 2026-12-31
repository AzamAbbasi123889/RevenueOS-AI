"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { ArrowUpRight, CheckCircle2, Clock3, Copy, Loader2, ShieldCheck, Sparkles } from "lucide-react";
import Link from "next/link";
import { api } from "@/lib/api";

type CommandResult = {
  execution: { id: string; workflow_key: string; status: string; plan: { goal: string; limit: number; country: string | null; industry: string; actions: string[] } };
  approval: { id: string; title: string; action_hash: string; status: string; estimated_cost: number };
  message: string;
};

const examples = [
  "Find 25 SaaS companies in the United Kingdom hiring AI engineers, research their operations and qualify relevant leads.",
  "Find 30 digital marketing agencies in Australia and identify potential automation opportunities.",
  "Review qualified leads and prepare personalized first-touch emails for human approval.",
  "Show companies in Germany that match our AI automation ideal customer profile.",
];

export default function CommandPage() {
  const [objective, setObjective] = useState(examples[0]);
  const [result, setResult] = useState<CommandResult | null>(null);
  const mutation = useMutation({
    mutationFn: () => api<CommandResult>("/api/v1/commands", { method: "POST", body: JSON.stringify({ objective }) }),
    onSuccess: setResult,
  });

  return <div className="mx-auto max-w-[1100px] space-y-6">
    <div><div className="flex items-center gap-2 text-xs font-semibold text-[#635BFF]"><Sparkles size={14}/> REVENUEOS AGENT WORKSPACE</div><h1 className="mt-2 text-[27px] font-semibold tracking-tight">AI Command Center</h1><p className="mt-1 max-w-2xl text-sm muted">Describe the revenue outcome you want. RevenueOS turns it into a structured plan, shows the approval boundary, then records execution results.</p></div>
    <div className="grid gap-5 lg:grid-cols-[1.45fr_1fr]">
      <section className="panel overflow-hidden">
        <div className="flex items-center justify-between border-b px-5 py-4" style={{ borderColor: "var(--line)" }}><div className="flex items-center gap-2"><div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#635BFF]/10 text-[#635BFF]"><Sparkles size={16}/></div><div><div className="text-sm font-semibold">Revenue objective</div><div className="text-[10px] muted">Natural language Â· Structured plan</div></div></div><span className="rounded-full border px-2 py-1 text-[9px] font-semibold muted" style={{ borderColor: "var(--line)" }}>SUPERVISOR AGENT</span></div>
        <div className="p-5"><label htmlFor="objective" className="mb-2 block text-xs font-semibold">What do you want to achieve?</label><textarea id="objective" className="input min-h-[180px] resize-y text-sm leading-6" value={objective} onChange={(e) => setObjective(e.target.value)} maxLength={2000} placeholder="Describe your ideal customer, location, signals and intended outcome..."/>
          <div className="mt-2 flex flex-wrap items-center justify-between gap-2"><span className="text-[10px] muted">{objective.length}/2000 characters</span><span className="text-[10px] muted">Demo mode Â· no external discovery provider called</span></div>
          {mutation.error && <p className="mt-3 rounded-lg bg-red-50 p-3 text-xs text-red-700">{(mutation.error as Error).message}</p>}
          <button disabled={mutation.isPending || objective.trim().length < 8} onClick={() => mutation.mutate()} className="btn-primary mt-4 flex w-full items-center justify-center gap-2 disabled:cursor-not-allowed disabled:opacity-60"><span>{mutation.isPending ? "Building execution plan..." : "Generate execution plan"}</span>{mutation.isPending ? <Loader2 size={15} className="animate-spin"/> : <ArrowUpRight size={15}/>}</button>
        </div>
        <div className="border-t px-5 py-4" style={{ borderColor: "var(--line)", background: "var(--surface-2)" }}><div className="mb-2 text-[10px] font-bold tracking-[.12em] muted">TRY A STARTER PROMPT</div><div className="space-y-2">{examples.map((example) => <button key={example} onClick={() => setObjective(example)} className="flex w-full items-center justify-between gap-3 rounded-lg border bg-[var(--surface)] px-3 py-2.5 text-left text-xs transition hover:border-[#635BFF]/40" style={{ borderColor: "var(--line)" }}><span>{example}</span><Copy size={13} className="shrink-0 muted"/></button>)}</div></div>
      </section>
      <div className="space-y-4">
        <section className="panel p-5"><div className="flex items-center gap-2"><ShieldCheck size={17} className="text-[#12B76A]"/><h2 className="text-sm font-semibold">Governed execution</h2></div><p className="mt-2 text-xs leading-5 muted">Sensitive actions are approval-gated. External sending is disabled until a provider is explicitly configured; verify search results before outreach.</p><div className="mt-4 space-y-3">{[{t:"Plan before action",d:"The objective is converted into explicit parameters."},{t:"Human approval",d:"The exact proposed action is hash-bound to the approval."},{t:"Traceable execution",d:"Results and errors are stored against a workflow execution."}].map((x,i)=><div key={x.t} className="flex gap-3"><div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#635BFF]/10 text-[10px] font-bold text-[#635BFF]">{i+1}</div><div><div className="text-xs font-semibold">{x.t}</div><div className="mt-0.5 text-[10px] muted">{x.d}</div></div></div>)}</div></section>
        <section className="panel p-5"><div className="flex items-center justify-between"><h2 className="text-sm font-semibold">Agent roster</h2><span className="text-[10px] muted">12 roles designed</span></div><div className="mt-3 grid grid-cols-2 gap-2">{["Supervisor","Discovery","Research","Enrichment","Qualification","Business Intel","Copywriting","Quality Assurance","Reply Classifier","CRM","Analytics","Knowledge"].map((x,i)=><div key={x} className="flex items-center gap-2 rounded-lg px-2 py-2 text-[10px]" style={{ background: "var(--surface-2)" }}><span className={`h-1.5 w-1.5 rounded-full ${i === 0 ? "bg-[#12B76A]" : "bg-slate-300"}`}/>{x}</div>)}</div><p className="mt-3 text-[10px] muted">The current local path uses deterministic planning and adapters. Provider-backed LangGraph execution requires an AI provider configuration.</p></section>
      </div>
    </div>

    {result && <section className="panel overflow-hidden"><div className="flex flex-wrap items-center justify-between gap-2 border-b px-5 py-4" style={{ borderColor: "var(--line)" }}><div className="flex items-center gap-2"><CheckCircle2 size={17} className="text-[#12B76A]"/><h2 className="text-sm font-semibold">Execution plan created</h2></div><span className="rounded-full bg-amber-50 px-2.5 py-1 text-[10px] font-semibold text-amber-700">{result.execution.status}</span></div>
      <div className="grid gap-4 p-5 md:grid-cols-2"><div><div className="text-[10px] font-bold tracking-widest muted">OBJECTIVE</div><p className="mt-2 text-sm leading-6">{result.execution.plan.goal}</p><div className="mt-4 grid grid-cols-2 gap-3"><div className="rounded-lg p-3" style={{ background: "var(--surface-2)" }}><div className="text-[10px] muted">Requested company limit</div><div className="mt-1 text-xl font-semibold kpi">{result.execution.plan.limit}</div></div><div className="rounded-lg p-3" style={{ background: "var(--surface-2)" }}><div className="text-[10px] muted">Estimated API cost</div><div className="mt-1 text-xl font-semibold kpi">$0.00</div></div></div></div><div><div className="text-[10px] font-bold tracking-widest muted">STRUCTURED PARAMETERS</div><div className="mt-2 space-y-2 text-xs"><PlanRow label="Industry" value={result.execution.plan.industry}/><PlanRow label="Country" value={result.execution.plan.country ?? "Not specified"}/><PlanRow label="Workflow" value={result.execution.workflow_key}/><PlanRow label="Execution ID" value={result.execution.id}/><PlanRow label="Approval" value={result.approval.status}/></div><div className="mt-4 rounded-lg border p-3 text-xs" style={{ borderColor: "var(--line)" }}><div className="font-semibold">Planned actions</div>{result.execution.plan.actions.map((action) => <div key={action} className="mt-2 flex items-center gap-2 muted"><CheckCircle2 size={12} className="text-[#12B76A]"/>{action.replaceAll("_", " ")}</div>)}</div></div></div>
      <div className="flex flex-wrap items-center justify-between gap-3 border-t px-5 py-4" style={{ borderColor: "var(--line)", background: "var(--surface-2)" }}><div className="text-xs muted"><Clock3 size={13} className="mr-1 inline"/>Research is waiting for human approval. No records have been modified yet.</div><Link href="/app/approvals" className="btn-primary flex items-center gap-2 text-xs">Review approval <ArrowUpRight size={14}/></Link></div>
    </section>}
  </div>;
}

function PlanRow({ label, value }: { label: string; value: string }) { return <div className="flex items-center justify-between gap-4"><span className="muted">{label}</span><span className="max-w-[65%] truncate text-right font-semibold">{value}</span></div>; }
