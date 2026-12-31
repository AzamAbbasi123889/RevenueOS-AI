import { NextRequest, NextResponse } from "next/server";

const cookieName = "revenueos_session";

async function forward(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const origin = process.env.REVENUEOS_API_URL;
  if (!origin) return new Response("API unavailable", { status: 503 });
  const { path } = await context.params;
  const route = path.map(encodeURIComponent).join("/");
  const login = route === "auth/login" && request.method === "POST";
  if (request.method !== "GET" && request.headers.get("sec-fetch-site") === "cross-site") {
    return new Response(null, { status: 403 });
  }
  const token = request.cookies.get(cookieName)?.value;
  if (!login && !token) return new Response(null, { status: 401 });
  const headers = new Headers();
  for (const key of ["content-type", "x-workspace-id"]) {
    const value = request.headers.get(key);
    if (value) headers.set(key, value);
  }
  if (token && !login) headers.set("Authorization", `Bearer ${token}`);
  const upstream = await fetch(`${origin}/api/v1/${route}${request.nextUrl.search}`, {
    method: request.method, headers, cache: "no-store", redirect: "manual",
    body: request.method === "GET" ? undefined : await request.arrayBuffer(),
  });
  if (login && upstream.ok) {
    const result = await upstream.json();
    const response = NextResponse.json({ ok: true });
    response.cookies.set(cookieName, result.access_token, {
      httpOnly: true, secure: true, sameSite: "lax", path: "/", maxAge: 3600,
    });
    return response;
  }
  return new Response(upstream.body, {
    status: upstream.status,
    headers: { "content-type": upstream.headers.get("content-type") || "application/json", "cache-control": "no-store" },
  });
}

export { forward as GET, forward as POST, forward as PATCH, forward as DELETE, forward as PUT };
