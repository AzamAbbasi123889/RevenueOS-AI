"use client";

import { useEffect, useState } from "react";

export default function WorkspaceEntry() {
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const token = new URLSearchParams(window.location.hash.slice(1)).get("session");
    if (!token) {
      window.location.replace("/app/dashboard");
      return;
    }
    window.history.replaceState(null, "", "/login");
    fetch("/backend/api/v1/session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    }).then(response => {
      if (!response.ok) throw new Error("Session unavailable");
      window.location.replace("/app/dashboard");
    }).catch(() => setFailed(true));
  }, []);

  return <main className="p-8">{failed ? "Session expired. Reopen your private shortcut." : "Opening RevenueOS?"}</main>;
}
