"use client";

import { FormEvent, useState } from "react";
import { motion } from "motion/react";
import { ArrowRight, CheckCircle2, Loader2, Sparkles } from "lucide-react";
import Link from "next/link";
import { api } from "@/lib/api";

type CommandPreviewResult = {
  execution: { status: string; plan: { limit: number; country: string | null; industry: string } };
  approval: { title: string };
};

export function ProductPreview() {
  const [objective, setObjective] = useState("Find 20 SaaS companies in the United Kingdom hiring AI engineers and qualify them.");
  const [result, setResult] = useState<CommandPreviewResult | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  async function run(e: FormEvent) {
    e.preventDefault(); setLoading(true); setError("");
    try { const response = await api<CommandPreviewResult>("/api/v1/commands", { method: "POST", body: JSON.stringify({ objective }) }); setResult(response); }
    catch (err) { setError((err as Error).message); }
    finally { setLoading(false); }
  }
  return <div className="overflow-hidden rounded-2xl border bg-white text-slate-900 shadow-[0_28px_90px_-40px_rgba(15,23,42,.4)]" style={{ borderColor: "#E5E7EB" }}>
    <div className="flex items-center justify-between border-b px-4 py-3" style={{ borderColor: "#E5E7EB" }}><div className="flex items-center gap-2"><div className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#635BFF] text-xs font-black text-white">R</div><div><div className="text-xs font-bold">RevenueOS AI</div><div className="text-[9px] text-slate-400">Command Center preview</div></div></div><span className="rounded-full bg-emerald-50 px-2 py-1 text-[9px] font-semibold text-emerald-700">SANDBOX</span></div>
    <div className="grid md:grid-cols-[1.1fr_.9fr]">
      <form onSubmit={run} className="border-b p-4 md:border-b-0 md:border-r" style={{ borderColor: "#E5E7EB" }}><div className="mb-3 flex items-center gap-2 text-[11px] font-bold text-[#635BFF]"><Sparkles size={13}/> WHAT SHOULD REVENUEOS DO?</div><textarea value={objective} onChange={(e)=>setObjective(e.target.value)} className="min-h-[118px] w-full resize-none rounded-xl border border-slate-200 p-3 text-xs leading-5 outline-none focus:border-[#635BFF]"/><button disabled={loading || objective.length < 8} className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg bg-[#635BFF] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-[#4F46E5] disabled:opacity-60">{loading ? <><Loader2 size={13} className="animate-spin"/> Creating plan</> : <>Generate plan <ArrowRight size={13}/></>}</button>{error && <div className="mt-2 text-[10px] text-red-600">{error}</div>}<div className="mt-3 text-[9px] text-slate-400">Creates a real, approval-gated execution plan in the demo workspace.</div></form>
      <div className="bg-slate-50/70 p-4"><div className="mb-3 flex items-center justify-between"><div className="text-[11px] font-bold">EXECUTION PLAN</div><span className="text-[9px] text-slate-400">{result ? result.execution.status : "Awaiting input"}</span></div>
        {result ? <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="space-y-3"><div className="rounded-xl border border-slate-200 bg-white p-3"><div className="text-[9px] text-slate-400">DISCOVERY PARAMETERS</div><div className="mt-2 grid grid-cols-2 gap-2"><div><div className="text-[9px] text-slate-400">Company limit</div><div className="text-lg font-bold">{result.execution.plan.limit}</div></div><div><div className="text-[9px] text-slate-400">Industry</div><div className="mt-1 text-xs font-semibold">{result.execution.plan.industry}</div></div></div><div className="mt-2 text-[10px] text-slate-500">Country: {result.execution.plan.country ?? "Not specified"}</div></div><div className="rounded-xl border border-amber-200 bg-amber-50 p-3"><div className="flex items-center gap-2 text-[10px] font-bold text-amber-800"><CheckCircle2 size={13}/> Human approval required</div><div className="mt-1 text-[10px] leading-4 text-amber-700">{result.approval.title}</div></div><Link href="/app/dashboard" className="inline-flex items-center gap-1 text-[10px] font-semibold text-[#635BFF]">Open the workspace <ArrowRight size={11}/></Link></motion.div> : <div className="flex h-[225px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 text-center"><div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#635BFF]/10 text-[#635BFF]"><Sparkles size={18}/></div><div className="mt-3 text-xs font-semibold">Your revenue plan appears here</div><p className="mt-1 max-w-[200px] text-[10px] leading-4 text-slate-400">Submit an objective to get structured filters and a human approval request.</p></div>}
      </div>
    </div>
  </div>;
}

export function RoiCalculator() {
  const [leads, setLeads] = useState(300);
  const [hours, setHours] = useState(8);
  const [rate, setRate] = useState(35);
  const estimatedHours = Math.round(leads * hours / 40);
  const estimatedValue = estimatedHours * rate;
  return <div className="rounded-2xl border bg-white p-5 text-slate-900" style={{ borderColor: "#E5E7EB" }}>
    <div className="text-xs font-bold">Estimate your research capacity</div><p className="mt-1 text-[10px] text-slate-500">A planning calculator, not a guaranteed savings claim. Adjust inputs to model your team's current workload.</p>
    <div className="mt-5 space-y-4"><Slider label="Leads researched per month" value={leads} min={50} max={2000} step={50} onChange={setLeads}/><Slider label="Hours spent per 40 leads" value={hours} min={1} max={30} step={1} onChange={setHours}/><Slider label="Internal hourly cost (USD)" value={rate} min={10} max={150} step={5} onChange={setRate}/></div>
    <div className="mt-5 grid grid-cols-2 gap-3"><div className="rounded-xl bg-slate-50 p-3"><div className="text-[9px] text-slate-500">Monthly research hours modeled</div><div className="mt-1 text-2xl font-bold">{estimatedHours.toLocaleString()}</div></div><div className="rounded-xl bg-violet-50 p-3"><div className="text-[9px] text-violet-700">Modeled labor value</div><div className="mt-1 text-2xl font-bold text-violet-800">${estimatedValue.toLocaleString()}</div></div></div>
  </div>;
}

function Slider({ label, value, min, max, step, onChange }: { label: string; value: number; min: number; max: number; step: number; onChange: (n:number)=>void }) {
  return <label className="block"><div className="mb-2 flex items-center justify-between text-[10px] font-semibold"><span>{label}</span><span>{value.toLocaleString()}</span></div><input type="range" min={min} max={max} step={step} value={value} onChange={(e)=>onChange(Number(e.target.value))} className="w-full accent-[#635BFF]"/></label>;
}
