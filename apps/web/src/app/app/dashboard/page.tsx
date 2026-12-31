"use client";

import { useQuery } from "@tanstack/react-query";
import { Activity, BadgeCheck, Bot, Building2, CalendarCheck, CircleDollarSign, Clock3, Mail, Plus, Target, Users, Workflow } from "lucide-react";
import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import Link from "next/link";
import { api, DashboardData } from "@/lib/api";

const currency = (value: number) => new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(value);
const number = (value: number) => new Intl.NumberFormat("en-US").format(value);

function Kpi({ title, value, hint, icon: Icon, accent = "#635BFF", href }: { title: string; value: string; hint: string; icon: React.ElementType; accent?: string; href: string }) {
  return <Link href={href} className="panel group block p-4 transition hover:-translate-y-0.5 hover:shadow-md sm:p-5">
    <div className="flex items-start justify-between"><span className="text-xs font-medium muted">{title}</span><span className="flex h-8 w-8 items-center justify-center rounded-lg" style={{ background: `${accent}14`, color: accent }}><Icon size={16}/></span></div>
    <div className="mt-4 text-[27px] font-semibold tracking-[-.06em] kpi">{value}</div>
    <div className="mt-1 flex items-center gap-1 text-[10px] muted"><span>{hint}</span><span className="ml-auto text-[#635BFF] opacity-0 transition group-hover:opacity-100">View →</span></div>
  </Link>;
}

export default function DashboardPage() {
  const [period, setPeriod] = useState("30d");
  const { data, isLoading, error, refetch } = useQuery({ queryKey: ["dashboard", period], queryFn: () => api<DashboardData>(`/api/v1/dashboard?period=${period}`) });
  const metrics = data?.metrics;
  const preview = error instanceof Error && error.message.startsWith("Open your private");

  return <div className="space-y-6">
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div><div className="flex items-center gap-2 text-xs font-semibold text-[#635BFF]"><span className="h-1.5 w-1.5 rounded-full bg-[#635BFF]"/> REVENUE INTELLIGENCE</div><h1 className="mt-2 text-[26px] font-semibold tracking-tight sm:text-[30px]">Revenue dashboard</h1><p className="mt-1 text-sm muted">Here’s what’s happening across your revenue workspace.</p></div>
      <div className="flex flex-wrap items-center gap-2"><select className="input w-auto text-xs" value={period} onChange={(e) => setPeriod(e.target.value)}><option value="today">Today</option><option value="7d">Last 7 days</option><option value="30d">Last 30 days</option><option value="90d">Last 90 days</option><option value="all">All time</option></select><button className="btn-secondary flex items-center gap-2 text-xs" onClick={() => void refetch()}><Activity size={14}/> Refresh</button><Link href="/app/command" className="btn-primary flex items-center gap-2 text-xs"><Plus size={14}/> New command</Link></div>
    </div>

    <div className="flex items-center gap-2 rounded-lg border px-3 py-2.5 text-xs" style={{ background: "rgba(247,144,9,.07)", borderColor: "rgba(247,144,9,.2)", color: "#B54708" }}>
      <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[9px] font-bold">DEMO DATA</span> All figures below are live queries against this workspace’s clearly labeled synthetic dataset. No customer records or real outreach are included.
    </div>

    {preview && <div className="panel p-6">
      <h2 className="text-lg font-semibold">Dashboard preview</h2>
      <p className="mt-2 text-sm muted">Open your private RevenueOS shortcut to view live records.</p>
      <div className="mt-5 grid grid-cols-2 gap-4 lg:grid-cols-4">
        {["Total leads", "Companies researched", "Qualified leads", "Pending approvals"].map(label =>
          <div key={label} className="rounded-xl border p-4"><div>{label}</div><div className="mt-2 text-2xl">?</div></div>
        )}
      </div>
    </div>}
    {error && !preview && <div className="panel flex items-center justify-between p-4 text-sm"><span className="text-[#F04438]">{(error as Error).message}</span><button className="btn-secondary" onClick={() => void refetch()}>Retry</button></div>}
    {isLoading ? <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">{Array.from({ length: 8 }).map((_, i) => <div key={i} className="panel h-[132px] animate-pulse p-5"><div className="h-3 w-24 rounded bg-[var(--surface-2)]"/><div className="mt-6 h-7 w-20 rounded bg-[var(--surface-2)]"/></div>)}</div> : metrics && <>
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <Kpi title="Total leads" value={number(metrics.total_leads)} hint={`${number(metrics.new_leads)} added in period`} icon={Target} href="/app/leads"/>
        <Kpi title="Companies researched" value={number(metrics.companies_researched)} hint="Company profiles stored" icon={Building2} accent="#0E9384" href="/app/companies"/>
        <Kpi title="Qualified leads" value={number(metrics.qualified_leads)} hint="In active sales stages" icon={BadgeCheck} accent="#12B76A" href="/app/scoring"/>
        <Kpi title="Pending approvals" value={number(metrics.pending_approvals)} hint="Human review required" icon={Clock3} accent="#F79009" href="/app/approvals"/>
      </div>
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <Kpi title="Emails sent" value={number(metrics.emails_sent)} hint={`${number(metrics.emails_drafted)} drafts awaiting review`} icon={Mail} accent="#0E9384" href="/app/campaigns"/>
        <Kpi title="Replies received" value={number(metrics.replies_received)} hint={`${number(metrics.positive_replies)} positive intent`} icon={Users} accent="#12B76A" href="/app/inbox"/>
        <Kpi title="Meetings booked" value={number(metrics.meetings_booked)} hint="Scheduled in workspace" icon={CalendarCheck} accent="#7A5AF8" href="/app/meetings"/>
        <Kpi title="Active pipeline" value={currency(metrics.pipeline_value)} hint={`${currency(metrics.weighted_pipeline)} weighted value`} icon={CircleDollarSign} accent="#F79009" href="/app/deals"/>
      </div>
      <div className="grid gap-4 xl:grid-cols-[1.5fr_1fr]">
        <section className="panel p-4 sm:p-5"><div className="flex items-start justify-between"><div><h2 className="text-sm font-semibold">Lead lifecycle</h2><p className="mt-1 text-xs muted">Current records grouped by CRM stage</p></div><Link href="/app/pipeline" className="text-xs font-semibold text-[#635BFF]">Open pipeline →</Link></div>
          <div className="mt-4 h-[260px]">{data?.lead_stages.length ? <ResponsiveContainer width="100%" height="100%"><BarChart data={data.lead_stages} margin={{ top: 10, right: 4, left: -20, bottom: 4 }}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--line)"/><XAxis dataKey="name" tick={{ fill: "var(--muted)", fontSize: 10 }} axisLine={false} tickLine={false} interval={0} angle={-18} textAnchor="end" height={54}/><YAxis tick={{ fill: "var(--muted)", fontSize: 10 }} axisLine={false} tickLine={false}/><Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 10, fontSize: 12 }}/><Bar dataKey="count" fill="#635BFF" radius={[5,5,0,0]} maxBarSize={34}/></BarChart></ResponsiveContainer> : <EmptyChart/>}</div>
        </section>
        <section className="panel p-4 sm:p-5"><div><h2 className="text-sm font-semibold">Lead score distribution</h2><p className="mt-1 text-xs muted">Deterministic evidence-weighted scores</p></div>
          <div className="relative mt-1 h-[220px]">{data?.lead_score_buckets.some((x) => x.count > 0) ? <><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={data.lead_score_buckets} dataKey="count" nameKey="bucket" innerRadius={62} outerRadius={88} paddingAngle={3} stroke="none">{["#635BFF", "#12B76A", "#F79009", "#7A5AF8", "#98A2B3"].map((c, i) => <Cell key={i} fill={c}/>)}</Pie><Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 10, fontSize: 12 }}/></PieChart></ResponsiveContainer><div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center"><div className="text-3xl font-semibold kpi">{number(metrics.total_leads)}</div><div className="text-[10px] muted">total leads</div></div></> : <EmptyChart/>}</div>
          <div className="grid grid-cols-2 gap-x-3 gap-y-2">{data?.lead_score_buckets.map((x, i) => <div key={x.bucket} className="flex items-center gap-2 text-[10px] muted"><span className="h-2 w-2 rounded-sm" style={{ background: ["#635BFF", "#12B76A", "#F79009", "#7A5AF8", "#98A2B3"][i] }}/>{x.bucket}<span className="ml-auto font-semibold" style={{ color: "var(--text)" }}>{x.count}</span></div>)}</div>
        </section>
      </div>
      <div className="grid gap-4 xl:grid-cols-[1.2fr_1fr]">
        <section className="panel p-4 sm:p-5"><div className="flex items-center justify-between"><div><h2 className="text-sm font-semibold">Pipeline by stage</h2><p className="mt-1 text-xs muted">Open and closed opportunity value</p></div><Link href="/app/deals" className="text-xs font-semibold text-[#635BFF]">View deals →</Link></div>
          <div className="mt-4 h-[230px]">{data?.deal_stages.length ? <ResponsiveContainer width="100%" height="100%"><BarChart data={data.deal_stages} layout="vertical" margin={{ left: 10, right: 20 }}><CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="var(--line)"/><XAxis type="number" tick={{ fill: "var(--muted)", fontSize: 10 }} axisLine={false} tickLine={false}/><YAxis type="category" dataKey="stage" width={125} tick={{ fill: "var(--muted)", fontSize: 10 }} axisLine={false} tickLine={false}/><Tooltip formatter={(v) => currency(Number(v))} contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 10, fontSize: 12 }}/><Bar dataKey="value" fill="#0E9384" radius={[0,5,5,0]} maxBarSize={22}/></BarChart></ResponsiveContainer> : <EmptyChart/>}</div>
        </section>
        <section className="panel p-4 sm:p-5"><div className="flex items-center justify-between"><div><h2 className="text-sm font-semibold">Workspace health</h2><p className="mt-1 text-xs muted">Measured from stored execution records</p></div><Workflow size={17} className="muted"/></div>
          <div className="mt-5 space-y-5">
            <HealthRow label="Workflow success rate" value={`${metrics.workflow_success_rate}%`} pct={metrics.workflow_success_rate}/>
            <HealthRow label="Positive reply share" value={metrics.replies_received ? `${Math.round(metrics.positive_replies / metrics.replies_received * 100)}%` : "—"} pct={metrics.replies_received ? metrics.positive_replies / metrics.replies_received * 100 : 0}/>
            <HealthRow label="Won revenue" value={currency(metrics.revenue_won)} pct={metrics.pipeline_value + metrics.revenue_won > 0 ? metrics.revenue_won / (metrics.pipeline_value + metrics.revenue_won) * 100 : 0}/>
            <div className="flex items-center justify-between border-t pt-4 text-xs" style={{ borderColor: "var(--line)" }}><span className="muted">Tracked AI spend</span><span className="font-semibold">{currency(metrics.ai_cost_usd)}</span></div>
            <div className="flex items-center justify-between text-xs"><span className="muted">Token consumption</span><span className="font-semibold">{metrics.ai_tokens === null ? "Not connected" : number(metrics.ai_tokens)}</span></div>
          </div>
        </section>
      </div>
      <section className="panel p-4 sm:p-5"><div className="flex items-center justify-between"><div><h2 className="text-sm font-semibold">Recent activity</h2><p className="mt-1 text-xs muted">Latest recorded workspace events</p></div><Link href="/app/activity" className="text-xs font-semibold text-[#635BFF]">View all →</Link></div>
        <div className="mt-3 divide-y" style={{ borderColor: "var(--line)" }}>{data?.activity.map((event) => <div key={event.id} className="flex items-start gap-3 py-3"><span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg" style={{ background: "var(--surface-2)" }}><Activity size={14} className="muted"/></span><div className="min-w-0 flex-1"><div className="text-xs font-semibold">{event.action.replaceAll("_", " ")}</div><div className="mt-0.5 text-xs muted">{event.description}</div></div><time className="shrink-0 text-[10px] muted">{new Date(event.created_at).toLocaleDateString()}</time></div>)}{!data?.activity.length && <p className="py-6 text-center text-xs muted">No activity recorded yet.</p>}</div>
      </section>
      <div className="grid gap-3 md:grid-cols-3">
        <QuickAction href="/app/command" icon={Bot} title="Run an AI command" desc="Turn a revenue objective into an approved plan."/>
        <QuickAction href="/app/leads" icon={Target} title="Explore qualified leads" desc="Inspect evidence, score factors and next steps."/>
        <QuickAction href="/app/approvals" icon={BadgeCheck} title="Review pending approvals" desc="Keep sensitive actions under human control."/>
      </div>
    </>}
  </div>;
}

function EmptyChart() { return <div className="flex h-full items-center justify-center text-xs muted">No records available for this view.</div>; }
function HealthRow({ label, value, pct }: { label: string; value: string; pct: number }) { return <div><div className="mb-2 flex justify-between text-xs"><span className="muted">{label}</span><span className="font-semibold">{value}</span></div><div className="h-1.5 overflow-hidden rounded-full" style={{ background: "var(--surface-2)" }}><div className="h-full rounded-full bg-[#635BFF]" style={{ width: `${Math.max(0, Math.min(100, pct))}%` }}/></div></div>; }
function QuickAction({ href, icon: Icon, title, desc }: { href: string; icon: React.ElementType; title: string; desc: string }) { return <Link href={href} className="panel flex items-center gap-3 p-4 transition hover:-translate-y-0.5 hover:shadow-md"><span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#635BFF]/10 text-[#635BFF]"><Icon size={17}/></span><span><span className="block text-xs font-semibold">{title}</span><span className="mt-1 block text-[10px] muted">{desc}</span></span></Link>; }
