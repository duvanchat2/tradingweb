'use client';
import type { ReactNode } from 'react';
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { PanelIcon } from './PanelIcons';
type NavGroup={title:string;links:ReadonlyArray<readonly [string,string,string]>};
const groups:ReadonlyArray<NavGroup>=[
  {title:'PRINCIPAL',links:[['dashboard','Inicio','dashboard'],['notifications','Notificaciones','bell']]},
  {title:'FINANZAS',links:[['wallets','Wallets','wallet'],['swap','Swap','swap'],['stake','CDT / Stake','stake'],['market','Mercado','market'],['transactions','Movimientos','transactions'],['payments','Depositar / Retirar','payments']]},
  {title:'CUENTA',links:[['chat','Chat en vivo','chat'],['support','Soporte','support'],['profile','Ajustes','settings'],['verification','Verificación','verification']]},
];
const titles:Record<string,string>=Object.fromEntries(groups.flatMap(group=>group.links).map(([route,label])=>[route,label]));
type Language='es'|'en'|'pt';
const translations:Record<Language,Record<string,string>>={
  es:{PRINCIPAL:'PRINCIPAL',FINANZAS:'FINANZAS',CUENTA:'CUENTA',Inicio:'Inicio',Notificaciones:'Notificaciones',Wallets:'Wallets',Swap:'Swap','CDT / Stake':'CDT / Stake',Mercado:'Mercado',Movimientos:'Movimientos','Depositar / Retirar':'Depositar / Retirar','Chat en vivo':'Chat en vivo',Soporte:'Soporte',Ajustes:'Ajustes','Verificación':'Verificación','Panel de cliente':'Panel de cliente','Mi cuenta':'Mi cuenta',Cliente:'Cliente','Cerrar sesión':'Cerrar sesión'},
  en:{PRINCIPAL:'MAIN',FINANZAS:'FINANCE',CUENTA:'ACCOUNT',Inicio:'Home',Notificaciones:'Notifications',Wallets:'Wallets',Swap:'Swap','CDT / Stake':'CDT / Stake',Mercado:'Market',Movimientos:'Transactions','Depositar / Retirar':'Deposit / Withdraw','Chat en vivo':'Live chat',Soporte:'Support',Ajustes:'Settings','Verificación':'Verification','Panel de cliente':'Client panel','Mi cuenta':'My account',Cliente:'Client','Cerrar sesión':'Sign out'},
  pt:{PRINCIPAL:'PRINCIPAL',FINANZAS:'FINANÇAS',CUENTA:'CONTA',Inicio:'Início',Notificaciones:'Notificações',Wallets:'Carteiras',Swap:'Swap','CDT / Stake':'CDT / Stake',Mercado:'Mercado',Movimientos:'Movimentos','Depositar / Retirar':'Depositar / Sacar','Chat en vivo':'Chat ao vivo',Soporte:'Suporte',Ajustes:'Configurações','Verificación':'Verificação','Panel de cliente':'Painel do cliente','Mi cuenta':'Minha conta',Cliente:'Cliente','Cerrar sesión':'Sair'},
};
export function activePanelSection(pathname:string){
  const segments=pathname.split('?')[0].split('#')[0].split('/').filter(Boolean);
  if(segments[0]==='app')segments.shift();
  return segments[0]||'dashboard';
}
function Brand(){return <><img src="/app/brand/isotipo.svg" width="35" height="30" alt=""/><strong>global efecty</strong></>}
export default function PanelShell({children,csrf,unreadCount}:{children:ReactNode;csrf:string;unreadCount:number}){
  const [open,setOpen]=useState(false);const [theme,setTheme]=useState<'dark'|'light'>('dark');const [language,setLanguage]=useState<Language>('es');
  const rawPath=usePathname();const section=activePanelSection(rawPath);
  useEffect(()=>setOpen(false),[rawPath]);
  useEffect(()=>{const close=(event:KeyboardEvent)=>event.key==='Escape'&&setOpen(false);window.addEventListener('keydown',close);return()=>window.removeEventListener('keydown',close)},[]);
  useEffect(()=>{const saved=localStorage.getItem('tradingweb-theme')==='light'?'light':'dark';setTheme(saved);document.documentElement.setAttribute('data-theme',saved)},[]);
  useEffect(()=>{const color=localStorage.getItem('tradingweb-accent');if(color&&/^#[0-9a-fA-F]{6}$/.test(color)){document.documentElement.style.setProperty('--ge-cyan',color);document.documentElement.style.setProperty('--cyan',color)}for(const key of ['compact','large','balances','motion','tables','filled'])document.documentElement.toggleAttribute('data-pref-'+key,localStorage.getItem('tradingweb-pref-'+key)==='true')},[]);
  useEffect(()=>{const saved=localStorage.getItem('tradingweb-language');if(saved==='en'||saved==='pt'||saved==='es')setLanguage(saved)},[]);
  function toggleTheme(){const next=theme==='dark'?'light':'dark';setTheme(next);localStorage.setItem('tradingweb-theme',next);document.documentElement.setAttribute('data-theme',next)}
  const tr=(value:string)=>translations[language][value]||value;
  return <div className={`panel-shell${open?' menu-open':''}`}>
    <aside className="panel-sidebar" id="client-sidebar"><Link className="panel-brand" href="/dashboard"><Brand/></Link><nav aria-label="Navegación principal">{groups.map(group=><section className="nav-group" key={group.title}><small>{tr(group.title)}</small>{group.links.map(([href,label,icon])=><Link key={href} href={`/${href}`} aria-current={section===href?'page':undefined}><PanelIcon name={icon}/><span>{tr(label)}</span>{href==='notifications'&&unreadCount>0&&<i aria-label={`${unreadCount} sin leer`}>{unreadCount}</i>}</Link>)}</section>)}</nav><div className="panel-sidebar-foot"><div className="sidebar-user"><span>GE</span><div><b>{tr('Mi cuenta')}</b><small>{tr('Cliente')}</small></div></div><form action="/app/session/logout" method="post"><input type="hidden" name="_csrf" value={csrf}/><button className="panel-logout" type="submit"><PanelIcon name="logout"/>{tr('Cerrar sesión')}</button></form></div></aside>
    <button className="panel-backdrop" type="button" aria-label="Cerrar menú" onClick={()=>setOpen(false)}/>
    <div className="panel-workspace"><header className="panel-topbar"><button className="panel-menu-toggle" type="button" aria-controls="client-sidebar" aria-expanded={open} aria-label="Abrir menú" onClick={()=>setOpen(value=>!value)}><span/><span/><span/></button><div className="topbar-title"><small>{tr('Panel de cliente')}</small><strong>{tr(titles[section]||'Global Efecty')}</strong></div><div className="panel-top-actions"><label className="language-picker" aria-label="Idioma del menú"><span>🌐</span><select aria-label="Idioma del menú" value={language} onChange={event=>{const next=event.target.value as Language;setLanguage(next);localStorage.setItem('tradingweb-language',next)}}><option value="es">ES</option><option value="en">EN</option><option value="pt">PT</option></select></label><button className="top-action" type="button" aria-label={theme==='dark'?'Activar modo claro':'Activar modo oscuro'} aria-pressed={theme==='light'} onClick={toggleTheme}><PanelIcon name="sun"/></button><Link className="top-action" href="/notifications" aria-label="Notificaciones"><PanelIcon name="bell"/><i/></Link><Link className="user-chip" href="/profile" aria-label="Mi perfil"><span>GE</span><b>{tr('Mi cuenta')}</b></Link></div></header><main className="panel-content">{children}</main></div>
  </div>;
}
