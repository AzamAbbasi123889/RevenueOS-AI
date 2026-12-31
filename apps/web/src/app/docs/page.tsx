import Link from "next/link";
import { ArrowLeft, ArrowUpRight, BookOpen, Database, Workflow } from "lucide-react";

const commands = [
  { title: "Start the complete local stack", code: "cp .env.example .env\ndocker compose up -d --build" },
  { title: "Run the API without Docker", code: "python -m venv .venv\npython -m pip install -e \"./apps/api[dev,documents]\"\ncd apps/api\nuvicorn app.main:app --reload --port 8000" },
  { title: "Run the web app", code: "cd apps/web\nnpm install\nnpm run dev" },
  { title: "Validate n8n exports", code: "python scripts/import_workflows.py" },
];

export default function DocsPage() {
  return <main className="min-h-screen bg-[#F8FAFC] px-5 py-10 text-[#101828] sm:py-16">
    <div className="mx-auto max-w-[900px]">
      <Link href="/" className="inline-flex items-center gap-2 text-xs font-medium text-slate-500 hover:text-slate-900"><ArrowLeft size={14}/> RevenueOS AI</Link>
      <div className="mt-8 flex items-center gap-3"><div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#635BFF] text-white"><BookOpen size={20}/></div><div><div className="text-[10px] font-bold tracking-[.15em] text-[#635BFF]">DEVELOPER RESOURCES</div><h1 className="mt-1 text-3xl font-semibold tracking-tight">Setup guide</h1></div></div>
      <p className="mt-4 max-w-2xl text-sm leading-6 text-slate-500">Run RevenueOS AI locally, inspect its API, and connect the optional automation services. The local demo starts with fictional data and keeps email in a sandbox.</p>
      <div className="mt-8 grid gap-3 sm:grid-cols-3">
        <a href="http://localhost:8000/api/docs" className="rounded-xl border border-slate-200 bg-white p-4 transition hover:border-violet-300"><Database size={17} className="text-[#635BFF]"/><div className="mt-3 text-xs font-semibold">API reference</div><div className="mt-1 text-[10px] text-slate-500">Swagger UI · OpenAPI</div><div className="mt-3 inline-flex items-center gap-1 text-[10px] font-semibold text-[#635BFF]">Open API <ArrowUpRight size={12}/></div></a>
        <a href="http://localhost:5678" className="rounded-xl border border-slate-200 bg-white p-4 transition hover:border-violet-300"><Workflow size={17} className="text-[#635BFF]"/><div className="mt-3 text-xs font-semibold">n8n editor</div><div className="mt-1 text-[10px] text-slate-500">Workflow imports</div><div className="mt-3 inline-flex items-center gap-1 text-[10px] font-semibold text-[#635BFF]">Open n8n <ArrowUpRight size={12}/></div></a>
        <Link href="/app/dashboard" className="rounded-xl border border-slate-200 bg-white p-4 transition hover:border-violet-300"><BookOpen size={17} className="text-[#635BFF]"/><div className="mt-3 text-xs font-semibold">Guest workspace</div><div className="mt-1 text-[10px] text-slate-500">Explore synthetic data</div><div className="mt-3 inline-flex items-center gap-1 text-[10px] font-semibold text-[#635BFF]">Enter demo <ArrowUpRight size={12}/></div></Link>
      </div>
      <section className="mt-8 space-y-3">{commands.map((item, index) => <article key={item.title} className="rounded-xl border border-slate-200 bg-white p-5"><div className="flex items-center justify-between"><h2 className="text-sm font-semibold">{index + 1}. {item.title}</h2><span className="text-[10px] text-slate-400">LOCAL DEVELOPMENT</span></div><pre className="mt-3 overflow-x-auto rounded-lg bg-[#101828] p-4 text-[11px] leading-5 text-slate-100"><code>{item.code}</code></pre></article>)}</section>
      <section className="mt-8 rounded-xl border border-amber-200 bg-amber-50 p-5"><div className="text-xs font-bold text-amber-900">Development status</div><p className="mt-2 text-xs leading-5 text-amber-800">This repository includes a tested API vertical slice and UI source. The n8n exports are trigger-to-callback integration wrappers; they are not complete provider workflows. Docker runtime, n8n import/execution and the Next.js production build still need verification in an environment with the required services and dependencies.</p><Link href="/app/dashboard" className="mt-4 inline-flex items-center gap-2 text-xs font-semibold text-amber-900">Continue to the demo <ArrowUpRight size={13}/></Link></section>
    </div>
  </main>;
}
