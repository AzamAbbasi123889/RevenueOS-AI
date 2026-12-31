"use client";

import { useState, type FormEvent } from "react";
import { api, API_BASE } from "@/lib/api";

export default function LoginPage() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      await api("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify(Object.fromEntries(form)),
      });
      window.location.replace("/app/dashboard");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Sign-in failed");
      setBusy(false);
    }
  }

  if (API_BASE !== "/backend") {
    return <a href="/app/dashboard">Open dashboard</a>;
  }

  return <main className="grid min-h-screen place-items-center bg-slate-50 p-6">
    <form onSubmit={submit} className="grid w-full max-w-sm gap-4 rounded-2xl bg-white p-8 text-slate-900 shadow">
      <h1 className="text-xl font-semibold">RevenueOS</h1>
      <label>Email<input required type="email" name="email" autoComplete="username" className="mt-1 w-full rounded-lg border p-3" /></label>
      <label>Password<input required type="password" name="password" autoComplete="current-password" className="mt-1 w-full rounded-lg border p-3" /></label>
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      <button disabled={busy} className="rounded-lg bg-indigo-600 p-3 text-white">{busy ? "Signing in?" : "Sign in"}</button>
    </form>
  </main>;
}
