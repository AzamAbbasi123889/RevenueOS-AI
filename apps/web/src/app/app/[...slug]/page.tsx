import { ModuleView } from "@/components/module-view";

const labels: Record<string, string> = {
  activity: "Activity Feed", notifications: "Notifications", companies: "Company Intelligence", people: "People",
  enrichment: "Data Enrichment", scoring: "Lead Scoring", "saved-searches": "Saved Searches", pipeline: "CRM Pipeline",
  contacts: "Contacts", deals: "Deals", campaigns: "Campaigns", sequences: "Sequences", inbox: "Unified Inbox",
  meetings: "Meetings", tasks: "Tasks", agents: "AI Agents", workflows: "Workflow Library", "workflow-monitor": "Workflow Monitor",
  "scheduled-jobs": "Scheduled Jobs", executions: "Execution History", "knowledge-graph": "Knowledge Graph", knowledge: "Knowledge Base",
  analytics: "Analytics", evaluation: "AI Evaluation", costs: "Cost Tracking", integrations: "Integrations", team: "Team Management",
  "api-keys": "API Keys", "audit-logs": "Audit Logs", settings: "Settings",
};

export default async function ModulePage({ params }: { params: Promise<{ slug: string[] }> }) {
  const { slug } = await params;
  const key = slug.join("/");
  return <ModuleView moduleKey={key} title={labels[key] ?? "Workspace Module"}/>;
}
