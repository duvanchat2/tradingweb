'use client';
import {useState} from 'react';
type Row=Record<string,any>;
export default function UserWallets({accounts,depositWallets}:{accounts:Row[];depositWallets:Row[]}){
 const [query,setQuery]=useState(''),[filter,setFilter]=useState('Todos');
 const rows=accounts.filter(a=>a.type==='main').filter(a=>{
  const active=depositWallets.some(w=>w.currency===a.currency);
  return (a.currency.toLowerCase().includes(query.toLowerCase()))&&(filter==='Todos'||filter==='Con saldo'&&Number(a.balance)>0||filter==='Wallet activa'&&active);
 });
 return <><div className="user-wallet-filter"><input aria-label="Buscar activo o código" placeholder="Buscar activo o código" value={query} onChange={e=>setQuery(e.target.value)}/><div>{['Todos','Con saldo','Wallet activa'].map(f=><button type="button" className={filter===f?'selected':''} key={f} onClick={()=>setFilter(f)}>{f}</button>)}</div></div><div className="user-wallet-grid">{rows.map(a=>{const w=depositWallets.find(w=>w.currency===a.currency);return <div key={a.id}><div><b>{a.currency}</b><strong>{Number(a.balance).toLocaleString('en-US',{maximumFractionDigits:8})}</strong></div><span>{a.balance} {a.currency}</span><small>{w?`${w.network} · ${w.address}`:'Sin dirección de depósito activa'}</small></div>})}</div>{!rows.length&&<p className="user-profile-empty">No hay wallets para este filtro.</p>}</>;
}
