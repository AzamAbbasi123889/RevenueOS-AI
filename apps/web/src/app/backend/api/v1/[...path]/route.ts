import { NextRequest, NextResponse } from "next/server";
import demo from "./sample.json";

export async function GET(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const key = (await context.params).path.join("/");
  if (!Object.hasOwn(demo, key)) return NextResponse.json({ detail: "Unavailable in the public demo" }, { status: 404 });
  const data = demo[key as keyof typeof demo];
  const query = request.nextUrl.searchParams;
  if (key === "leads") {
    const search = (query.get("q") || "").toLowerCase();
    const minimum = Number(query.get("min_score") || 0);
    const items = demo.leads.items.filter(lead => lead.score >= minimum &&
      [lead.company, lead.email, lead.contact_name].some(value => value?.toLowerCase().includes(search)));
    return NextResponse.json({ ...demo.leads, items, total: items.length });
  }
  if (key === "approvals" && query.get("status_filter")) {
    const items = demo.approvals.items.filter(item => item.status === query.get("status_filter"));
    return NextResponse.json({ ...demo.approvals, items, total: items.length });
  }
  return NextResponse.json(data);
}

export function POST() {
  return NextResponse.json({ detail: "The public demo is read-only." }, { status: 403 });
}

export { POST as PUT, POST as PATCH, POST as DELETE };
