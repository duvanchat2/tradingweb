"use client";

import { useState } from "react";

export default function CopyAddress({ address, iconOnly = false }: { address: string; iconOnly?: boolean }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(address);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  }
  return <button className="admin-code-copy" type="button" onClick={copy} aria-label={copied ? "Dirección copiada" : "Copiar dirección de depósito"} title={copied ? "Copiada" : "Copiar dirección"}>▣ {!iconOnly && (copied ? "Copiada" : "Copiar")}</button>;
}
