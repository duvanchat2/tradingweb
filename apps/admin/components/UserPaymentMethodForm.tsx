'use client';
import {useState} from 'react';
import ActionForm from './ActionForm';
import banks from '../data/transfer-banks.json';
type Bank={id:number;name:string};
const catalog=banks as Record<string,Bank[]>;
export default function UserPaymentMethodForm({csrf,userId,holder}:{csrf:string;userId:number;holder:string}){
 const [type,setType]=useState<'bank'|'card'|'crypto'>('bank'),[country,setCountry]=useState(''),[bankId,setBankId]=useState('');
 const rows=catalog[country]||[];
 return <ActionForm action="payment_method_create" csrf={csrf} initial={{user_id:userId}} label="Agregar método" className="user-profile-method-form" showReset={false}>
  <input type="hidden" name="type" value={type}/><div className="user-method-tabs">{(['bank','card','crypto'] as const).map(t=><button key={t} type="button" className={type===t?'selected':''} onClick={()=>setType(t)}>{t==='bank'?'▰ Banco':t==='card'?'▣ Tarjeta':'₿ Crypto'}</button>)}</div>
  <label>Etiqueta<input name="label" required placeholder="Ej.: cuenta principal"/></label>
  <label>Nombre del titular<input name="holder_name" defaultValue={holder} required/></label>
  {type==='bank'&&<div className="user-method-bank"><label>Tipo de transferencia<input value="Transferencia internacional" readOnly/></label><label>País<select name="bank_country" value={country} onChange={e=>{setCountry(e.target.value);setBankId('')}} required><option value="">Selecciona el país</option>{Object.keys(catalog).map(c=><option key={c} value={c}>{c}</option>)}</select></label><label>Banco<select name="bank_id" value={bankId} onChange={e=>setBankId(e.target.value)} required disabled={!country}><option value="">{country?'Selecciona el banco':'Primero selecciona un país'}</option>{rows.map(b=><option key={b.id} value={b.id}>{b.name}</option>)}</select></label><label>Número de cuenta<input name="bank_account" minLength={4} maxLength={64} required/></label></div>}
  {type==='card'&&<div className="user-profile-two"><label>Marca<input name="card_brand" required placeholder="Visa / Mastercard"/></label><label>Últimos 4 dígitos<input name="card_last4" required pattern="[0-9]{4}" maxLength={4}/></label></div>}
  {type==='crypto'&&<div className="user-profile-two"><label>Red<input name="network" required placeholder="TRC20"/></label><label>Dirección<input name="wallet_address" required maxLength={256}/></label></div>}
  {type==='bank'&&<input type="hidden" name="bank_name" value={rows.find(b=>String(b.id)===bankId)?.name||''} />}
 </ActionForm>;
}
