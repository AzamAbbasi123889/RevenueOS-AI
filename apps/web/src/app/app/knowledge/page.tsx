"use client";

import { ChangeEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, FileText, Search, UploadCloud } from "lucide-react";
import { api } from "@/lib/api";

type DocumentItem = { id: string; filename: string; content_type: string; status: string; characters: number; created_at: string };
type SearchResult = { items: { document_id: string; filename: string; text: string; matched_terms: number; retrieval: string }[]; note: string };

export default function KnowledgePage() {
  const [query, setQuery] = useState("");
  const [notice, setNotice] = useState("");
  const queryClient = useQueryClient();
  const docs = useQuery({ queryKey: ["knowledge-documents"], queryFn: () => api<{ items: DocumentItem[]; total: number }>("/api/v1/knowledge/documents") });
  const search = useQuery({ queryKey: ["knowledge-search", query], queryFn: () => api<SearchResult>(`/api/v1/knowledge/search?q=${encodeURIComponent(query)}`), enabled: query.trim().length >= 2 });
  const upload = useMutation({
    mutationFn: (file: File) => { const form = new FormData(); form.append("file", file); return api<{ id: string; filename: string; chunks: number; status: string }>("/api/v1/documents", { method: "POST", body: form }); },
    onSuccess: async (result) => { setNotice(`${result.filename} indexed into ${result.chunks} text chunk(s).`); await queryClient.invalidateQueries({ queryKey: ["knowledge-documents"] }); },
    onError: (error) => setNotice((error as Error).message),
  });

  function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (file) upload.mutate(file);
    event.target.value = "";
  }

  const results = search.data?.items ?? [];
  const showSearch = query.trim().length >= 2;

  return <div className="mx-auto max-w-[1120px] space-y-6">
    <div><div className="flex items-center gap-2 text-xs font-semibold text-[#635BFF]"><BookOpen size={14}/> WORKSPACE INTELLIGENCE</div><h1 className="mt-2 text-[27px] font-semibold tracking-tight">Knowledge Base</h1><p className="mt-1 text-sm muted">Upload sales playbooks and company documents. Retrieval is workspace-scoped and returns source documents.</p></div>
    {notice && <div role="status" className="rounded-lg border p-3 text-xs" style={{ borderColor: "var(--line)", background: "var(--surface)" }}>{notice}</div>}
    <section className="panel flex flex-col items-start gap-4 p-5 sm:flex-row sm:items-center"><div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#635BFF]/10 text-[#635BFF]"><UploadCloud size={20}/></div><div className="flex-1"><h2 className="text-sm font-semibold">Add a knowledge document</h2><p className="mt-1 text-xs muted">PDF, DOCX, TXT, Markdown or CSV. Maximum 5 MB per upload.</p></div><label className="btn-primary cursor-pointer text-xs">{upload.isPending ? "Indexing…" : "Upload document"}<input className="sr-only" type="file" accept=".pdf,.docx,.txt,.md,.markdown,.csv" disabled={upload.isPending} onChange={onFile}/></label></section>
    <section className="panel overflow-hidden"><div className="border-b p-4" style={{ borderColor: "var(--line)" }}><div className="relative"><Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 muted"/><input className="input pl-9 text-xs" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search documents by phrase or topic…"/></div></div>
      {showSearch ? <div className="divide-y" style={{ borderColor: "var(--line)" }}>{search.isLoading && <p className="p-5 text-xs muted">Searching workspace knowledge…</p>}{results.map((result, index) => <article key={`${result.document_id}-${index}`} className="p-4"><div className="flex items-center gap-2 text-xs font-semibold"><FileText size={14} className="text-[#635BFF]"/>{result.filename}<span className="ml-auto text-[10px] muted">{result.matched_terms} matching terms</span></div><p className="mt-2 text-xs leading-5 muted">{result.text}</p><div className="mt-2 text-[10px] muted">Retrieval: {result.retrieval}</div></article>)}{!search.isLoading && results.length === 0 && <p className="p-8 text-center text-xs muted">No matching chunks. Try another query or upload a relevant document.</p>}{search.data?.note && <p className="border-t p-3 text-[10px] muted" style={{ borderColor: "var(--line)" }}>{search.data.note}</p>}</div> : <div className="divide-y" style={{ borderColor: "var(--line)" }}>{docs.data?.items.map((document) => <div key={document.id} className="flex items-center gap-3 p-4"><div className="flex h-9 w-9 items-center justify-center rounded-lg" style={{ background: "var(--surface-2)" }}><FileText size={16} className="muted"/></div><div className="min-w-0 flex-1"><div className="truncate text-xs font-semibold">{document.filename}</div><div className="mt-1 text-[10px] muted">{document.content_type} · {document.characters.toLocaleString()} characters</div></div><span className="rounded-full bg-emerald-50 px-2 py-1 text-[9px] font-semibold text-emerald-700">{document.status}</span></div>)}{docs.isLoading && <p className="p-5 text-xs muted">Loading documents…</p>}{docs.data?.items.length === 0 && <p className="p-10 text-center text-xs muted">No documents yet. Upload a playbook or case study to begin.</p>}</div>}
    </section>
  </div>;
}
