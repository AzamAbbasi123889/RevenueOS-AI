import { NextRequest, NextResponse } from "next/server";

const cookieName = "revenueos_session";

async function forward(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const origin = process.env.REVENUEOS_API_URL;
  if (!origin) return new Response("API unavailable", { status: 503 });
  const { path } = await context.params;
  const route = path.map(encodeURIComponent).join("/");
  if (request.method !== "GET" && request.headers.get("sec-fetch-site") === "cross-site") {
    return new Response(null, { status: 403 });
  }
  const exchange = route === "session" && request.method === "POST";
  const token = exchange ? (await request.json()).token : request.cookies.get(cookieName)?.value;
  if (!token || typeof token !== "string") return new Response(null, { status: 401 });
  const headers = new Headers();
  for (const key of ["content-type", "x-workspace-id"]) {
    const value = request.headers.get(key);
    if (value) headers.set(key, value);
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (exchange) {
    const profile = await fetch(`${origin}/api/v1/workspace/profile`, { headers, cache: "no-store" });
    if (!profile.ok) return new Response(null, { status: profile.status });
    const response = NextResponse.json({ ok: true });
    response.cookies.set(cookieName, token, {
      httpOnly: true, secure: true, sameSite: "lax", path: "/", maxAge: 3600,
    });
    return response;
  }
  const upstream = await fetch(`${origin}/api/v1/${route}${request.nextUrl.search}`, {
    method: request.method, headers, cache: "no-store", redirect: "manual",
    body: request.method === "GET" ? undefined : await request.arrayBuffer(),
  });
  return new Response(upstream.body, {
    status: upstream.status,
    headers: { "content-type": upstream.headers.get("content-type") || "application/json", "cache-control": "no-store" },
  });
}

export { forward as GET, forward as POST, forward as PATCH, forward as DELETE, forward as PUT };
