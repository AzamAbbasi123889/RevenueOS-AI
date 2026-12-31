"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import {
  Activity, ArrowLeftRight, Bell, Bot, Building2, ChevronDown, Command, Database,
  FileText, GitBranch, Inbox, LayoutDashboard, LifeBuoy, Menu, Moon, Search,
  Settings2, ShieldCheck, Sparkles, Target, Users, Workflow, X, Sun, BriefcaseBusiness,
} from "lucide-react";

const sections = [
  { title: "MAIN", items: [
    ["Dashboard", "/app/dashboard", LayoutDashboard], ["AI Command Center", "/app/command", Sparkles], ["Activity Feed", "/app/activity", Activity], ["Notifications", "/app/notifications", Bell],
  ]},
  { title: "PROSPECTING", items: [
    ["Lead Explorer", "/app/leads", Target], ["Company Intelligence", "/app/companies", Building2], ["People", "/app/people", Users], ["Data Enrichment", "/app/enrichment", ArrowLeftRight], ["Lead Scoring", "/app/scoring", Sparkles], ["Saved Searches", "/app/saved-searches", Search],
  ]},
  { title: "SALES", items: [
    ["CRM Pipeline", "/app/pipeline", GitBranch], ["Contacts", "/app/contacts", Users], ["Companies", "/app/companies", Building2], ["Deals", "/app/deals", BriefcaseBusiness], ["Campaigns", "/app/campaigns", Target], ["Sequences", "/app/sequences", Workflow], ["Unified Inbox", "/app/inbox", Inbox], ["Meetings", "/app/meetings", Users], ["Tasks", "/app/tasks", FileText],
  ]},
  { title: "AUTOMATION", items: [
    ["AI Agents", "/app/agents", Bot], ["Workflow Library", "/app/workflows", Workflow], ["Workflow Monitor", "/app/workflow-monitor", Activity], ["Approval Center", "/app/approvals", ShieldCheck], ["Scheduled Jobs", "/app/scheduled-jobs", GitBranch], ["Execution History", "/app/executions", Activity],
  ]},
  { title: "INTELLIGENCE", items: [
    ["Knowledge Graph", "/app/knowledge-graph", GitBranch], ["Knowledge Base", "/app/knowledge", Database], ["Analytics", "/app/analytics", Activity], ["AI Evaluation", "/app/evaluation", Sparkles], ["Cost Tracking", "/app/costs", Database],
  ]},
  { title: "ADMINISTRATION", items: [
    ["Integrations", "/app/integrations", ArrowLeftRight], ["Team Management", "/app/team", Users], ["API Keys", "/app/api-keys", ShieldCheck], ["Audit Logs", "/app/audit-logs", FileText], ["Settings", "/app/settings", Settings2],
  ]},
] as const;

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [dark, setDark] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [workspaceOpen, setWorkspaceOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [workspaceId, setWorkspaceId] = useState("");
  const queryClient = useQueryClient();
  const { data: workspaces = [] } = useQuery({ queryKey: ["workspaces"], queryFn: () => api<{ id: string; name: string; role: string; is_demo: boolean }[]>("/api/v1/workspaces") });
  const { data: currentUser } = useQuery({ queryKey: ["current-user"], queryFn: () => api<{ id: string; email: string; full_name: string; role: string; workspace: { id: string; name: string; is_demo: boolean } }>("/api/v1/workspace/profile") });
  const { data: notifications } = useQuery({ queryKey: ["notifications"], queryFn: () => api<{ items: { id: string; title: string; body: string; severity: string; read: boolean; created_at: string }[] }>("/api/v1/notifications") });

  const allItems = useMemo(() => sections.flatMap((section) => section.items.map(([label, href]) => ({ label, href }))), []);
  const suggestions = allItems.filter((item) => item.label.toLowerCase().includes(query.toLowerCase())).slice(0, 8);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  useEffect(() => {
    setWorkspaceId(window.localStorage.getItem("revenueos_workspace_id") ?? "");
  }, []);

  const activeWorkspace = workspaces.find((workspace) => workspace.id === workspaceId) ?? workspaces[0];
  function selectWorkspace(id: string) {
    window.localStorage.setItem("revenueos_workspace_id", id);
    setWorkspaceId(id);
    setWorkspaceOpen(false);
    void queryClient.invalidateQueries();
    router.refresh();
  }

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") { event.preventDefault(); setSearchOpen((v) => !v); }
      if (event.key === "Escape") { setSearchOpen(false); setNotificationsOpen(false); setMobileOpen(false); setWorkspaceOpen(false); setProfileOpen(false); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const width = collapsed ? "w-[76px]" : "w-[250px]";
  const sidebar = (
    <aside className={`sidebar ${width} fixed inset-y-0 left-0 z-40 hidden flex-col transition-all duration-200 lg:flex`}>
      <div className="flex h-[68px] items-center justify-between border-b px-4" style={{ borderColor: "var(--line)" }}>
        <Link href="/app/dashboard" className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#635BFF] text-sm font-black text-white">R</div>
          {!collapsed && <div className="min-w-0"><div className="text-[14px] font-bold tracking-tight">RevenueOS <span className="text-[#635BFF]">AI</span></div><div className="text-[10px] muted">Revenue workspace</div></div>}
        </Link>
        {!collapsed && <button aria-label="Collapse sidebar" className="rounded-md p-1.5 muted hover:bg-[var(--surface-2)]" onClick={() => setCollapsed(true)}><ArrowLeftRight size={15}/></button>}
      </div>
      <div className="relative mx-3 mt-4">
        <button aria-label="Switch workspace" aria-expanded={workspaceOpen} onClick={() => setWorkspaceOpen((value) => !value)} className={`flex w-full items-center gap-2 rounded-lg border p-2.5 text-left ${collapsed ? "justify-center" : ""}`} style={{ borderColor: "var(--line)" }}>
          <div className="flex h-7 w-7 items-center justify-center rounded-md bg-violet-100 text-[11px] font-bold text-violet-700">{(activeWorkspace?.name ?? "R").slice(0,2).toUpperCase()}</div>
          {!collapsed && <><div className="min-w-0 flex-1"><div className="truncate text-xs font-semibold">{activeWorkspace?.name ?? "Workspace"}</div><div className="text-[10px] muted">{activeWorkspace?.role ?? currentUser?.role ?? "Member"} · {activeWorkspace?.is_demo ? "Sandbox data" : "Workspace"}</div></div><ChevronDown size={14} className="muted"/></>}
        </button>
        {workspaceOpen && <div className="absolute left-0 top-12 z-50 w-[240px] rounded-xl border p-2 shadow-xl" style={{ background: "var(--surface)", borderColor: "var(--line)" }}>
          <div className="px-2 py-1 text-[10px] font-bold muted">YOUR WORKSPACES</div>
          {workspaces.map((workspace) => <button key={workspace.id} onClick={() => selectWorkspace(workspace.id)} className="flex w-full items-center gap-2 rounded-lg px-2 py-2 text-left text-xs hover:bg-[var(--surface-2)]"><span className="h-2 w-2 rounded-full bg-[#12B76A]"/><span className="min-w-0 flex-1 truncate">{workspace.name}</span><span className="muted">{workspace.role}</span></button>)}
          {workspaces.length === 0 && <p className="px-2 py-3 text-xs muted">No workspace membership returned.</p>}
        </div>}
      </div>
      <nav className="mt-4 flex-1 space-y-5 overflow-y-auto px-3 pb-5">
        {sections.map((section) => <div key={section.title}>
          {!collapsed && <div className="mb-2 px-2 text-[9px] font-bold tracking-[.15em] muted">{section.title}</div>}
          <div className="space-y-0.5">
            {section.items.map(([label, href, Icon]) => <Link key={href + label} href={href} title={collapsed ? label : undefined} className={`nav-link ${pathname === href || (href !== "/app/dashboard" && pathname.startsWith(href + "/")) ? "active" : ""} ${collapsed ? "justify-center px-0" : ""}`}>
              <Icon size={16} strokeWidth={1.8}/>{!collapsed && <span>{label}</span>}
            </Link>)}
          </div>
        </div>)}
      </nav>
      <div className="border-t p-3" style={{ borderColor: "var(--line)" }}>
        {collapsed ? <button onClick={() => setCollapsed(false)} className="nav-link w-full justify-center"><ArrowLeftRight size={16}/></button> : <div className="rounded-lg p-3" style={{ background: "var(--surface-2)" }}>
          <div className="flex items-center gap-2 text-xs font-semibold"><LifeBuoy size={15}/> Need a hand?</div>
          <p className="mt-1 text-[10px] leading-4 muted">Explore setup guides and integration docs.</p>
          <Link className="mt-2 inline-block text-[11px] font-semibold text-[#635BFF]" href="/docs">View documentation →</Link>
        </div>}
      </div>
    </aside>
  );

  return <div className="app-shell">
    {sidebar}
    {mobileOpen && <div className="fixed inset-0 z-50 bg-black/40 lg:hidden" onClick={() => setMobileOpen(false)}>
      <aside className="sidebar flex h-full w-[280px] flex-col" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between border-b p-4" style={{ borderColor: "var(--line)" }}><span className="font-bold">RevenueOS AI</span><button onClick={() => setMobileOpen(false)}><X size={18}/></button></div>
        <nav className="flex-1 space-y-4 overflow-y-auto p-3">{sections.map((section) => <div key={section.title}><div className="mb-2 px-2 text-[10px] font-bold muted">{section.title}</div>{section.items.map(([label, href, Icon]) => <Link key={href + label} href={href} onClick={() => setMobileOpen(false)} className={`nav-link ${pathname === href ? "active" : ""}`}><Icon size={16}/>{label}</Link>)}</div>)}</nav>
      </aside>
    </div>}
    <div className={`transition-all duration-200 ${collapsed ? "lg:pl-[76px]" : "lg:pl-[250px]"}`}>
      <header className="sticky top-0 z-30 flex h-[68px] items-center justify-between border-b px-4 sm:px-6" style={{ background: "var(--surface)", borderColor: "var(--line)" }}>
        <div className="flex items-center gap-3">
          <button aria-label="Open menu" className="rounded-lg p-2 hover:bg-[var(--surface-2)] lg:hidden" onClick={() => setMobileOpen(true)}><Menu size={18}/></button>
          <div className="hidden items-center gap-2 text-xs muted sm:flex"><span>Workspace</span><span>/</span><span className="font-semibold" style={{ color: "var(--text)" }}>{allItems.find((x) => x.href === pathname)?.label ?? "Revenue Intelligence"}</span></div>
          <button onClick={() => setSearchOpen(true)} className="ml-0 flex w-[210px] items-center gap-2 rounded-lg border px-3 py-2 text-xs muted sm:ml-4 sm:w-[260px]" style={{ borderColor: "var(--line)" }}><Search size={14}/><span className="flex-1 text-left">Search anything...</span><kbd className="rounded border px-1.5 py-0.5 text-[9px]" style={{ borderColor: "var(--line)" }}>Ctrl K</kbd></button>
        </div>
        <div className="flex items-center gap-1.5 sm:gap-3">
          {currentUser?.workspace.is_demo && (<span className="hidden rounded-full border px-2.5 py-1 text-[10px] font-semibold text-amber-700 sm:inline-flex" style={{ borderColor: "#FDE7C2", background: "#FFFAEB" }}>DEMO MODE</span>)}
          <button aria-label="Toggle theme" className="rounded-lg p-2 muted hover:bg-[var(--surface-2)]" onClick={() => setDark((v) => !v)}>{dark ? <Sun size={17}/> : <Moon size={17}/>}</button>
          <div className="relative"><button aria-label="Notifications" aria-expanded={notificationsOpen} className="relative rounded-lg p-2 muted hover:bg-[var(--surface-2)]" onClick={() => setNotificationsOpen((v) => !v)}><Bell size={17}/>{notifications?.items.some((item) => !item.read) && <span className="absolute right-1.5 top-1.5 h-1.5 w-1.5 rounded-full bg-[#635BFF]"/>}</button>
            {notificationsOpen && <div className="absolute right-0 top-11 w-[310px] rounded-xl border p-3 shadow-xl" style={{ background: "var(--surface)", borderColor: "var(--line)" }}><div className="flex items-center justify-between"><div className="text-sm font-semibold">Notifications</div><span className="text-[10px] muted">{notifications?.items.length ?? 0}</span></div><div className="mt-2 max-h-64 space-y-2 overflow-auto">{notifications?.items.slice(0,5).map((item) => <div key={item.id} className="rounded-lg p-2" style={{ background: "var(--surface-2)" }}><div className="text-xs font-semibold">{item.title}</div><p className="mt-1 text-[10px] muted">{item.body}</p></div>)}{(!notifications || notifications.items.length === 0) && <p className="py-3 text-xs muted">No notifications recorded in this workspace.</p>}</div><Link href="/app/notifications" onClick={() => setNotificationsOpen(false)} className="mt-3 inline-block text-xs font-semibold text-[#635BFF]">View all notifications →</Link></div>}
          </div>
          <div className="relative"><button aria-label="User profile menu" aria-expanded={profileOpen} onClick={() => setProfileOpen((value) => !value)} className="flex items-center gap-2 rounded-full p-1.5 hover:bg-[var(--surface-2)]"><div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#EAE8FF] text-xs font-bold text-[#5048DB]">{(currentUser?.full_name ?? "RO").split(" ").map((part) => part[0]).slice(0,2).join("").toUpperCase()}</div><span className="hidden text-xs font-semibold sm:inline">{currentUser?.full_name ?? "Workspace user"}</span><ChevronDown size={13} className="muted hidden sm:block"/></button>{profileOpen && <div className="absolute right-0 top-11 z-50 w-[230px] rounded-xl border p-3 shadow-xl" style={{ background: "var(--surface)", borderColor: "var(--line)" }}><div className="text-xs font-semibold">{currentUser?.full_name ?? "Workspace user"}</div><div className="mt-1 break-all text-[10px] muted">{currentUser?.email ?? "Demo session"}</div><div className="mt-1 text-[10px] muted">Role · {currentUser?.role ?? "Owner"}</div></div>}</div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-[1600px] p-4 sm:p-6 lg:p-8">{children}</main>
    </div>
    {searchOpen && <div className="fixed inset-0 z-[60] flex items-start justify-center bg-black/35 px-4 pt-[15vh]" onClick={() => setSearchOpen(false)}>
      <div className="w-full max-w-[560px] overflow-hidden rounded-2xl border shadow-2xl" style={{ background: "var(--surface)", borderColor: "var(--line)" }} onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center gap-3 border-b px-4" style={{ borderColor: "var(--line)" }}><Command size={17} className="muted"/><input autoFocus value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search modules and pages..." className="h-14 flex-1 bg-transparent text-sm outline-none"/><kbd className="text-xs muted">ESC</kbd></div>
        <div className="p-2">{suggestions.map((item) => <button key={item.href + item.label} onClick={() => { setSearchOpen(false); setQuery(""); router.push(item.href); }} className="flex w-full items-center rounded-lg px-3 py-2.5 text-left text-sm hover:bg-[var(--surface-2)]"><Search size={14} className="mr-3 muted"/>{item.label}<span className="ml-auto text-[10px] muted">Open</span></button>)}{suggestions.length === 0 && <p className="p-4 text-center text-xs muted">No matching pages found.</p>}</div>
        <div className="border-t px-4 py-2 text-[10px] muted" style={{ borderColor: "var(--line)" }}>Navigate to modules with ↑ ↓ · Open with Enter</div>
      </div>
    </div>}
  </div>;
}
