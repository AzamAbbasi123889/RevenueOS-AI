export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export function requestHeaders(): HeadersInit {
  if (typeof window === "undefined") return { "Content-Type": "application/json" };
  const workspaceId = window.localStorage.getItem("revenueos_workspace_id");
  return { ...(workspaceId ? { "X-Workspace-ID": workspaceId } : {}), "Content-Type": "application/json" };
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = { ...requestHeaders(), ...(init.headers ?? {}) } as Record<string, string>;
  if (typeof FormData !== "undefined" && init.body instanceof FormData) delete headers["Content-Type"];
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers, cache: "no-store" });
  if (response.status === 401 && API_BASE === "/backend") {
    throw new Error("Open your private RevenueOS shortcut to access this workspace.");
  }
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    const message = typeof payload.detail === "string" ? payload.detail : `Request failed (${response.status})`;
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export type DashboardData = {
  period: string;
  metrics: {
    total_leads: number; new_leads: number; qualified_leads: number; companies_researched: number;
    emails_drafted: number; emails_sent: number; replies_received: number; positive_replies: number;
    meetings_booked: number; active_deals: number; pipeline_value: number; weighted_pipeline: number;
    revenue_won: number; pending_approvals: number; workflow_success_rate: number; ai_cost_usd: number;
    ai_tokens: number | null;
  };
  lead_stages: { name: string; count: number }[];
  deal_stages: { stage: string; count: number; value: number }[];
  lead_score_buckets: { bucket: string; count: number }[];
  activity: { id: string; action: string; description: string; created_at: string }[];
  data_mode: string;
};
