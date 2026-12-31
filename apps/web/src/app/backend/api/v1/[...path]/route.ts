import { randomUUID, randomBytes } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";

const session = "revenueos_session";
const browser = "revenueos_browser";
const cookie = { httpOnly: true, secure: true, sameSite: "lax" as const, path: "/" };

async function start(request: NextRequest, origin: string) {
  if (request.cookies.has(session)) return NextResponse.json({ ready: true });
  const saved = request.cookies.get(browser)?.value;
  const identity = saved || `${randomUUID()}:${randomBytes(32).toString("hex")}`;
  const [id, password] = identity.split(":");
  const credentials = { email: `visitor-${id}@example.com`, password };
  const response = await fetch(`${origin}/api/v1/auth/${saved ? "login" : "register"}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(saved ? credentials : {
      ...credentials, full_name: "Workspace Visitor", organization_name: "RevenueOS",
    }),
    cache: "no-store",
  });
  if (!response.ok) return NextResponse.json({ detail: "Workspace setup failed." }, { status: response.status });
  const result = await response.json();
  const ready = NextResponse.json({ ready: true });
  ready.cookies.set(browser, identity, { ...cookie, maxAge: 2592000 });
  ready.cookies.set(session, result.access_token, { ...cookie, maxAge: 3300 });
  return ready;
}

async function forward(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const origin = process.env.REVENUEOS_API_URL;
  if (!origin) return new Response("API unavailable", { status: 503 });
  const { path } = await context.params;
  if (request.method !== "GET" && request.headers.get("sec-fetch-site") === "cross-site") {
    return new Response(null, { status: 403 });
  }
  if (path.join("/") === "session" && request.method === "POST") return start(request, origin);
  if (["auth", "automation-events", "demo"].includes(path[0])) return new Response(null, { status: 403 });
  const token = request.cookies.get(session)?.value;
  if (!token) return new Response(null, { status: 401 });
  const headers = new Headers({ Authorization: `Bearer ${token}` });
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("content-type", contentType);
  const route = path.map(encodeURIComponent).join("/");
  const upstream = await fetch(`${origin}/api/v1/${route}${request.nextUrl.search}`, {
    method: request.method, headers, cache: "no-store", redirect: "manual",
    body: request.method === "GET" ? undefined : await request.arrayBuffer(),
  });
  const response = new NextResponse(upstream.body, {
    status: upstream.status,
    headers: { "content-type": upstream.headers.get("content-type") || "application/json", "cache-control": "no-store" },
  });
  if (upstream.status === 401) response.cookies.delete(session);
  return response;
}

export { forward as GET, forward as POST, forward as PATCH, forward as DELETE, forward as PUT };
