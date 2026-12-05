"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

const colombiaDay = () => new Intl.DateTimeFormat("en-CA", {
  timeZone: "America/Bogota", year: "numeric", month: "2-digit", day: "2-digit",
}).format(new Date());

export default function RegistrationCode({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);
  const [expired, setExpired] = useState(false);
  const router = useRouter();
  useEffect(() => {
    setExpired(false);
    const renderedDay = colombiaDay();
    const refreshIfNewDay = () => {
      if (colombiaDay() !== renderedDay) { setExpired(true); router.refresh(); }
    };
    const timer = window.setInterval(refreshIfNewDay, 10_000);
    document.addEventListener("visibilitychange", refreshIfNewDay);
    return () => { window.clearInterval(timer); document.removeEventListener("visibilitychange", refreshIfNewDay); };
  }, [code, router]);
  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  }
  return <button className="admin-code-copy" type="button" onClick={copy} disabled={expired} aria-label={`Copiar código ${code}`}>▣ {expired ? "Actualizando…" : copied ? "Copiado" : "Copiar"}</button>;
}
