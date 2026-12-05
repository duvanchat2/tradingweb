'use client';

import { useState } from 'react';
import ClientActionForm from './ClientActionForm';
import { CryptoIcon } from './PanelIcons';

type Row = Record<string, any>;
const cash = (value: any, currency = '') => `${Number(value || 0).toLocaleString('es-CO', {maximumFractionDigits: 8})}${currency ? ` ${currency}` : ''}`;

function PlanCard({plan, available, csrf}: {plan: Row; available: number; csrf: string}) {
  const [amount, setAmount] = useState('');
  const days = Number(plan.term_days) > 0 ? Number(plan.term_days) : 30;
  const rate = Number(plan.apy) * days / 365 / 100;
  const principal = Number(amount || 0);
  const gain = principal * rate;
  const minimum = Number(plan.min_amount);
  const title = plan.name || `${plan.currency} ${Number(plan.term_days) > 0 ? `${plan.term_days}D` : 'Flexible'}`;
  const portion = (fraction: number) => setAmount((available * fraction).toFixed(8).replace(/\.?0+$/, ''));
  return <article>
    <header><CryptoIcon symbol={plan.currency} size={42}/><div><h3>{title}</h3><span>{Number(plan.term_days) > 0 ? `${plan.term_days} días` : 'Flexible'}</span></div></header>
    <strong>{Number(plan.apy).toFixed(2)}<small>% APY</small></strong>
    <p>{Number(plan.term_days) > 0 ? 'Rendimiento del periodo' : 'Estimación para 30 días'}: <b>{(rate * 100).toFixed(2)}%</b></p>
    <dl><dt>Moneda</dt><dd>{plan.currency}</dd><dt>Disponible</dt><dd>{cash(available, plan.currency)}</dd><dt>Mínimo</dt><dd>{cash(minimum, plan.currency)}</dd></dl>
    <div className="amount-presets" aria-label={`Porcentaje del saldo ${plan.currency}`}>
      <button type="button" onClick={() => portion(.25)}>25%</button><button type="button" onClick={() => portion(.5)}>50%</button><button type="button" onClick={() => portion(.75)}>75%</button><button type="button" onClick={() => portion(1)}>Todo</button>
    </div>
    <ClientActionForm action="stake" csrf={csrf} initial={{plan_id: plan.id}} label="Abrir CDT">
      <label>Cantidad a reinvertir<input name="amount" type="number" step="0.00000001" min={minimum} max={available} value={amount} onChange={event => setAmount(event.target.value)} placeholder={`Mínimo ${minimum}`} required/></label>
    </ClientActionForm>
    {available < minimum && <small className="plan-warning">Necesitas al menos {cash(minimum, plan.currency)} disponibles.</small>}
    <div className="stake-estimate"><b>Programa tu ganancia</b><span>{principal > 0 ? `${cash(principal, plan.currency)} + ${cash(gain, plan.currency)} estimados = ${cash(principal + gain, plan.currency)}` : 'Ingresa un monto para ver capital + rendimiento estimado.'}</span></div>
  </article>;
}

export default function StakeWorkspace({csrf, plans, positions, balances}: {csrf: string; plans: Row[]; positions: Row[]; balances: Record<string, number>}) {
  const [tab, setTab] = useState<'plans'|'mine'>('plans');
  return <section className="stake-workspace">
    <div className="stake-tabs" role="tablist" aria-label="CDT"><button type="button" role="tab" aria-selected={tab === 'plans'} className={tab === 'plans' ? 'active' : ''} onClick={() => setTab('plans')}>Planes CDT <i>{plans.length}</i></button><button type="button" role="tab" aria-selected={tab === 'mine'} className={tab === 'mine' ? 'active' : ''} onClick={() => setTab('mine')}>Mis CDT <i>{positions.length}</i></button></div>
    {tab === 'plans' ? <div className="stake-plan-grid">{plans.map(plan => <PlanCard key={plan.id} plan={plan} available={Number(balances[plan.currency] || 0)} csrf={csrf}/>)}</div> : <div className="my-stakes">{positions.length ? <div className="table-wrap"><table><thead><tr><th>Solicitud</th><th>Plan</th><th>Principal</th><th>Estado</th><th>Apertura</th><th>Nota</th></tr></thead><tbody>{positions.map(row => <tr key={row.id}><td>#{row.id}</td><td>#{row.plan_id}</td><td>{row.amount}</td><td>{row.status}</td><td>{row.opened_at || '—'}</td><td>{row.staff_note || '—'}</td></tr>)}</tbody></table></div> : <div className="empty-state"><span>◉</span><p>Aún no tienes CDT. Elige un plan para comenzar.</p></div>}</div>}
  </section>;
}
