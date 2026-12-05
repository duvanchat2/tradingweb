"use client";

import { useState } from "react";
import ActionForm from "./ActionForm";

const networks: Record<string, string[]> = {
  BTC: ["BITCOIN"], ETH: ["ERC20", "ARBITRUM", "OPTIMISM", "BASE"],
  USDT: ["TRC20", "ERC20", "BEP20", "POLYGON", "SOLANA"],
  USDC: ["ERC20", "TRC20", "BEP20", "POLYGON", "SOLANA"],
  BNB: ["BEP20"], XRP: ["XRP LEDGER"], SOL: ["SOLANA"],
  TRX: ["TRC20"], DOGE: ["DOGECOIN"],
};
const names: Record<string, string> = { BTC: "Bitcoin", ETH: "Ethereum", USDT: "Tether", USDC: "USD Coin", BNB: "BNB", XRP: "XRP", SOL: "Solana", TRX: "TRON", DOGE: "Dogecoin" };

type Wallet = { id: number; office_id: number; label: string; currency: string; network: string; address: string; is_active: boolean };
type Office = { id: number; name: string };

export default function DepositWalletForm({ row, csrf, offices, isSuperworker }: { row?: Wallet; csrf: string; offices: Office[]; isSuperworker: boolean }) {
  const [currency, setCurrency] = useState(row?.currency || "USDT");
  const [network, setNetwork] = useState(row?.network && networks[row.currency]?.includes(row.network) ? row.network : networks[row?.currency || "USDT"][0]);
  const [active, setActive] = useState(row?.is_active !== false);
  const changeCurrency = (value: string) => { setCurrency(value); setNetwork(networks[value][0]); };
  return <ActionForm action="deposit_wallet_save" csrf={csrf} initial={{ wallet_id: row?.id || 0 }}
    label={row ? "▣ Guardar cambios" : "▣ Agregar wallet"} showReset={false} className="admin-deposit-form">
    {isSuperworker && <label>Oficina<select name="office_id" required defaultValue={row?.office_id || ""}>
      <option value="" disabled>Selecciona una oficina</option>
      {offices.filter(office => office.id === row?.office_id || !('is_active' in office) || (office as Office & { is_active: boolean }).is_active).map(office => <option key={office.id} value={office.id}>{office.name}</option>)}
    </select></label>}
    <label>Etiqueta <small>(opcional)</small><input name="label" maxLength={150} defaultValue={row?.label || ""} placeholder="Ej: USDT principal TRC20" /></label>
    <div className="admin-deposit-pair">
      <label>Divisa<select name="currency" value={currency} onChange={event => changeCurrency(event.target.value)} required>
        {Object.keys(networks).map(code => <option key={code} value={code}>{code} — {names[code]}</option>)}
      </select></label>
      <label>Red<select name="network" value={network} onChange={event => setNetwork(event.target.value)} required>
        {networks[currency].map(value => <option key={value} value={value}>{value}</option>)}
      </select></label>
    </div>
    <label>Dirección de wallet<input name="address" required maxLength={256} defaultValue={row?.address || ""} placeholder="0x... · T... · bc1..." autoComplete="off" /></label>
    <label className="admin-deposit-active"><input type="checkbox" checked={active} onChange={event => setActive(event.target.checked)} /><input type="hidden" name="is_active" value={String(active)} /><span>Activa (los clientes la verán al elegir esta moneda y red)</span></label>
  </ActionForm>;
}
