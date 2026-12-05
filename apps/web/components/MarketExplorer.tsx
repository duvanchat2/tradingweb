'use client';
import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { article as MotionArticle } from 'motion/react-client';
import { CryptoIcon } from './PanelIcons';

type Asset=Record<string,any>;
const money=(value:unknown)=>Number(value||0).toLocaleString('es-CO',{maximumFractionDigits:8});
export default function MarketExplorer({prices}:{prices:Asset[]}){
  const [reduceMotion,setReduceMotion]=useState(true);
  useEffect(()=>{const media=window.matchMedia('(prefers-reduced-motion: reduce)');const sync=()=>setReduceMotion(media.matches);sync();media.addEventListener('change',sync);return()=>media.removeEventListener('change',sync)},[]);
  const [query,setQuery]=useState('');const [filter,setFilter]=useState<'all'|'up'|'down'>('all');const [sort,setSort]=useState('popular');
  const [urlReady,setUrlReady]=useState(false);
  useEffect(()=>{
    const read=()=>{const params=new URLSearchParams(window.location.search);setQuery(params.get('q')||'');const nextFilter=params.get('filter');setFilter(nextFilter==='up'||nextFilter==='down'?nextFilter:'all');const nextSort=params.get('sort');setSort(nextSort==='price'||nextSort==='change'?nextSort:'popular');setUrlReady(true)};
    read();window.addEventListener('popstate',read);return()=>window.removeEventListener('popstate',read);
  },[]);
  useEffect(()=>{
    if(!urlReady)return;
    const timer=window.setTimeout(()=>{const url=new URL(window.location.href);if(query)url.searchParams.set('q',query);else url.searchParams.delete('q');if(filter!=='all')url.searchParams.set('filter',filter);else url.searchParams.delete('filter');if(sort!=='popular')url.searchParams.set('sort',sort);else url.searchParams.delete('sort');window.history.replaceState(window.history.state,'',url)},200);
    return()=>window.clearTimeout(timer);
  },[query,filter,sort,urlReady]);
  const rows=useMemo(()=>prices.filter(row=>`${row.symbol} ${row.name||''}`.toLowerCase().includes(query.toLowerCase())).filter(row=>filter==='all'||(filter==='up'?Number(row.change_24h)>=0:Number(row.change_24h)<0)).sort((a,b)=>sort==='price'?Number(b.price)-Number(a.price):sort==='change'?Number(b.change_24h)-Number(a.change_24h):0),[prices,query,filter,sort]);
  return <><div className="market-search-row"><label><span className="sr-only">Buscar moneda</span><input type="search" value={query} onChange={event=>setQuery(event.target.value)} placeholder="Buscar moneda, ej. Bitcoin o BTC…"/></label><select aria-label="Ordenar monedas" value={sort} onChange={event=>setSort(event.target.value)}><option value="popular">Más populares primero</option><option value="price">Mayor precio</option><option value="change">Mayor subida</option></select></div><div className="market-filter-tabs" role="group" aria-label="Filtrar monedas"><button type="button" className={filter==='all'?'active':''} aria-pressed={filter==='all'} onClick={()=>setFilter('all')}>Todas</button><button type="button" className={filter==='up'?'active':''} aria-pressed={filter==='up'} onClick={()=>setFilter('up')}>Subieron</button><button type="button" className={filter==='down'?'active':''} aria-pressed={filter==='down'} onClick={()=>setFilter('down')}>Bajaron</button><span aria-live="polite">Viendo {rows.length} de {prices.length} monedas</span></div><div className="market-table"><div className="market-table-head"><span>Activo</span><span>Precio</span><span>24 h</span><span>Máximo / mínimo 24 h</span><span></span></div>{rows.map((row,index)=><MotionArticle key={row.symbol} initial={reduceMotion?false:{opacity:0,y:8}} animate={{opacity:1,y:0}} transition={{duration:.22,delay:reduceMotion?0:Math.min(index*.025,.15)}} layout={!reduceMotion}><div><CryptoIcon symbol={row.symbol} size={42}/><span><b>{row.name||row.symbol}</b><small>{row.symbol}</small></span></div><strong>${money(row.price)}</strong><em className={Number(row.change_24h)>=0?'positive':'negative'}>{Number(row.change_24h)>=0?'+':''}{Number(row.change_24h||0).toFixed(2)}%</em><span className="market-range"><b>${money(row.high_24h)}</b><small>${money(row.low_24h)}</small></span><Link href="/swap">Operar</Link></MotionArticle>)}</div>{!rows.length&&<p className="market-no-results" role="status">No encontramos monedas con ese criterio.</p>}</>;
}
