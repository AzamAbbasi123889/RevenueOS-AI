"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useMemo, useState } from "react";
import { Activity, ArrowUpRight, Plus, RefreshCw, Search, Settings2 } from "lucide-react";
import { api } from "@/lib/api";

const resources: Record<string, { endpoint: string; columns: string[]; note?: string }> = {
  activity: { endpoint: "/api/v1/activity", columns: ["action", "description", "entity_type", "created_at"] },
  notifications: { endpoint: "/api/v1/notifications", columns: ["title", "body", "severity", "read", "created_at"] },
  companies: { endpoint: "/api/v1/companies?limit=100", columns: ["name", "industry", "country", "city", "domain", "is_synthetic"] },
  people: { endpoint: "/api/v1/contacts", columns: ["name", "title", "email", "verification_status", "is_synthetic"] },
  contacts: { endpoint: "/api/v1/contacts", columns: ["name", "title", "email", "verification_status", "is_synthetic"] },
  deals: { endpoint: "/api/v1/deals", columns: ["name", "company", "stage", "amount", "probability", "weighted_amount"] },
  pipeline: { endpoint: "/api/v1/deals", columns: ["name", "company", "stage", "amount", "probability", "weighted_amount"] },
  campaigns: { endpoint: "/api/v1/campaigns", columns: ["name", "status", "channel", "daily_limit", "is_synthetic"] },
  tasks: { endpoint: "/api/v1/tasks", columns: ["title", "status", "priority", "due_date"] },
  meetings: { endpoint: "/api/v1/meetings", columns: ["title", "starts_at", "ends_at", "provider", "status"] },
  agents: { endpoint: "/api/v1/agents/catalog", columns: ["name", "key", "responsibility", "allowed_tools", "timeout_seconds", "token_budget", "prompt_version", "requires_human_approval"] },
  workflows: { endpoint: "/api/v1/automation/catalog", columns: ["code", "name", "key", "trigger", "active"] },
  "workflow-monitor": { endpoint: "/api/v1/workflow-executions", columns: ["workflow_name", "status", "trigger_source", "duration_ms", "created_at"] },
  executions: { endpoint: "/api/v1/workflow-executions", columns: ["workflow_name", "status", "trigger_source", "retry_count", "created_at"] },
  "scheduled-jobs": { endpoint: "/api/v1/workflow-executions", columns: ["workflow_name", "status", "trigger_source", "created_at"] },
  knowledge: { endpoint: "/api/v1/knowledge/documents", columns: ["filename", "content_type", "status", "characters", "created_at"] },
  integrations: { endpoint: "/api/v1/integrations", columns: ["name", "status", "configured", "verified", "required_env"] },
  "audit-logs": { endpoint: "/api/v1/audit-logs", columns: ["action", "resource_type", "resource_id", "created_at"] },
  costs: { endpoint: "/api/v1/costs", columns: ["workflow", "estimated_cost_usd", "status", "created_at"] },
};

export function ModuleView({ moduleKey, title }: { moduleKey: string; title: string }) {
  const resource = resources[moduleKey];
  const queryClient = useQueryClient();
  const [q, setQ] = useState("");
  const { data, error, isLoading } = useQuery({ queryKey: ["module", moduleKey], queryFn: () => api<Record<string, unknown>>(resource?.endpoint ?? "/api/v1/automation/catalog"), enabled: Boolean(resource) });
  const items = (Array.isArray(data?.items) ? data.items : Array.isArray(data) ? data : []) as Record<string, unknown>[];
  const filtered = useMemo(() => items.filter((row) => Object.values(row).some((v) => String(v ?? "").toLowerCase().includes(q.toLowerCase()))), [items, q]);
  const columns = resource?.columns ?? [];

  return <div className="space-y-5">
    <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end"><div><div className="flex items-center gap-2 text-xs font-semibold text-[#635BFF]"><Activity size={14}/> WORKSPACE</div><h1 className="mt-2 text-[27px] font-semibold tracking-tight">{title}</h1><p className="mt-1 max-w-2xl text-sm muted">Workspace-scoped data and configuration. Items shown here are read from the RevenueOS API.</p></div><div className="flex gap-2"><button onClick={() => void queryClient.invalidateQueries({ queryKey: ["module", moduleKey] })} className="btn-secondary flex items-center gap-2 text-xs"><RefreshCw size={13}/> Refresh</button>{moduleKey === "knowledge" && <Link href="/app/settings" className="btn-primary flex items-center gap-2 text-xs"><Plus size={13}/> Setup ingestion</Link>}</div></div>
    {!resource ? <div className="panel p-6"><div className="flex items-start gap-3"><div className="rounded-lg bg-[#635BFF]/10 p-2 text-[#635BFF]"><Settings2 size={18}/></div><div><h2 className="text-sm font-semibold">Module foundation available</h2><p className="mt-1 max-w-xl text-xs leading-5 muted">This area has a route and navigation entry. Its provider-specific operations are not enabled in this local build yet. Configure the related service and continue implementation without exposing false connection status.</p><Link href="/app/integrations" className="mt-4 inline-flex items-center gap-2 text-xs font-semibold text-[#635BFF]">Review integrations <ArrowUpRight size={13}/></Link></div></div></div> : <>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3"><Stat label="Records returned" value={filtered.length.toLocaleString()}/><Stat label="Workspace scope" value="Isolated"/><Stat label="Data connection" value="API-backed"/></div>
      {moduleKey === "integrations" && <div className="rounded-lg border px-3 py-2.5 text-xs" style={{ borderColor: "var(--line)", background: "var(--surface)" }}>Configured credentials are not automatically considered connected. The API currently marks all external credentials as unverified until a provider handshake is implemented.</div>}
      {moduleKey === "workflows" && <div className="rounded-lg border px-3 py-2.5 text-xs" style={{ borderColor: "var(--line)", background: "var(--surface)" }}>25 workflow exports are in <code>automation/n8n/workflows</code>. They import inactive and require n8n credentials and environment variables before activation.</div>}
      {error && <div className="panel p-4 text-sm text-[#F04438]">{(error as Error).message}</div>}
      <section className="panel overflow-hidden"><div className="flex items-center gap-2 border-b p-4" style={{ borderColor: "var(--line)" }}><div className="relative flex-1"><Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 muted"/><input className="input pl-9 text-xs" placeholder={`Search ${title.toLowerCase()}...`} value={q} onChange={(e) => setQ(e.target.value)}/></div><span className="text-[10px] muted">{filtered.length} records</span></div>
        <div className="table-wrap rounded-none border-0"><table className="data-table"><thead><tr>{columns.map((column) => <th key={column}>{column.replaceAll("_", " ")}</th>)}</tr></thead><tbody>{isLoading ? <tr><td colSpan={columns.length}><div className="h-6 animate-pulse rounded bg-[var(--surface-2)]"/></td></tr> : filtered.map((row, i) => <tr key={String(row.id ?? `${moduleKey}-${i}`)}>{columns.map((column) => <td key={column} className="max-w-[280px] truncate">{formatValue(row[column])}</td>)}</tr>)}{!isLoading && filtered.length === 0 && <tr><td colSpan={columns.length} className="py-12 text-center text-xs muted">No records in this view.</td></tr>}</tbody></table></div>
      </section>
    </>}
  </div>;
}

function formatValue(value: unknown) { if (typeof value === "boolean") return value ? "Yes" : "No"; if (value === null || value === undefined) return "—"; if (typeof value === "object") return JSON.stringify(value); return String(value); }
function Stat({ label, value }: { label: string; value: string }) { return <div className="panel p-4"><div className="text-[10px] muted">{label}</div><div className="mt-1 text-lg font-semibold kpi">{value}</div></div>; }
