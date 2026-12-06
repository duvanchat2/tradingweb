'use client';

import { useEffect, useState, type ReactNode } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import NavLink from './NavLink';
import AdminIcon from './AdminIcon';

const groups = [
  ['GENERAL', [['dashboard', 'Resumen']]],
  ['USUARIOS', [['users', 'Todos los usuarios'], ['offices', 'Oficinas']]],
  ['OPERACIONES', [['production', 'Producción'], ['notifications', 'Notificaciones'], ['kyc', 'KYC / Documentos'], ['payments', 'Pagos'], ['payment-methods', 'Métodos vinculados'], ['cards', 'Tarjetas'], ['swaps', 'Swaps'], ['credit', 'Agregar fondos'], ['deposit-wallets', 'Wallets depósito'], ['stake-plans', 'Planes stake'], ['stake-positions', 'Solicitudes CDT']]],
  ['SOPORTE', [['chats', 'Chat en vivo'], ['tickets', 'Tickets'], ['help', 'Centro de ayuda'], ['ranking', 'Ranking oficina']]],
] as const;
const names: Record<string, string> = Object.fromEntries(groups.flatMap((group) => group[1].map((link) => [link[0], link[1]] as [string, string])));
type Language = 'es' | 'en' | 'pt';
const translations: Record<Language, Record<string, string>> = {
  es: {},
  en: {GENERAL:'GENERAL', USUARIOS:'USERS', OPERACIONES:'OPERATIONS', SOPORTE:'SUPPORT', Resumen:'Overview', 'Todos los usuarios':'All users', Oficinas:'Offices', Producción:'Performance', Notificaciones:'Notifications', 'KYC / Documentos':'KYC / Documents', Pagos:'Payments', 'Métodos vinculados':'Linked methods', Tarjetas:'Cards', Swaps:'Swaps', 'Agregar fondos':'Add funds', 'Wallets depósito':'Deposit wallets', 'Planes stake':'Stake plans', 'Solicitudes CDT':'CDT requests', 'Chat en vivo':'Live chat', Tickets:'Tickets', 'Centro de ayuda':'Help center', 'Ranking oficina':'Office ranking', 'Cerrar sesión':'Sign out', 'Ir a la app':'Go to app', 'Perfil del cliente':'Client profile', 'Panel admin':'Admin panel', 'SÚPER ADMIN':'SUPER ADMIN', 'ADMIN OFICINA':'OFFICE ADMIN'},
  pt: {GENERAL:'GERAL', USUARIOS:'USUÁRIOS', OPERACIONES:'OPERAÇÕES', SOPORTE:'SUPORTE', Resumen:'Resumo', 'Todos los usuarios':'Todos os usuários', Oficinas:'Escritórios', Producción:'Produção', Notificaciones:'Notificações', 'KYC / Documentos':'KYC / Documentos', Pagos:'Pagamentos', 'Métodos vinculados':'Métodos vinculados', Tarjetas:'Cartões', Swaps:'Trocas', 'Agregar fondos':'Adicionar fundos', 'Wallets depósito':'Carteiras de depósito', 'Planes stake':'Planos de investimento', 'Solicitudes CDT':'Pedidos CDT', 'Chat en vivo':'Chat ao vivo', Tickets:'Chamados', 'Centro de ayuda':'Central de ajuda', 'Ranking oficina':'Ranking do escritório', 'Cerrar sesión':'Sair', 'Ir a la app':'Ir para o app', 'Perfil del cliente':'Perfil do cliente', 'Panel admin':'Painel admin', 'SÚPER ADMIN':'SUPER ADMIN', 'ADMIN OFICINA':'ADMIN ESCRITÓRIO'},
};

export default function AdminChrome({children, fullName, role, csrf}: {children: ReactNode; fullName: string; role: string; csrf: string}) {
  const [open, setOpen] = useState(false);
  const [language, setLanguage] = useState<Language>('es');
  useEffect(() => { const saved = localStorage.getItem('tradingweb-admin-language'); if (saved === 'en' || saved === 'pt') setLanguage(saved); }, []);
  const tr = (value: string) => translations[language][value] || value;
  const pathname = usePathname();
  const section = pathname.replace(/^\/admin(?=\/|$)/, '').split('/').filter(Boolean)[0] || 'dashboard';
  return <div className="shell">
    {open && <button className="sidebar-backdrop" type="button" aria-label="Cerrar menú" onClick={() => setOpen(false)}/>}
    <aside className={'sidebar' + (open ? ' is-open' : '')} aria-label="Navegación del administrador">
      <Link href="/dashboard" className="brand" onClick={() => setOpen(false)}><img className="brand-logo" src="/admin/brand/isotipo.svg" alt="" width="34" height="34"/><strong>global efecty</strong></Link>
      <span className="pill admin-tag"><span className="live-dot"/> PANEL ADMIN</span>
      <nav onClick={() => setOpen(false)}>{groups.map(([title, links]) => <section key={title}><h2>{tr(title)}</h2>{links.map(([path, label]) => <NavLink key={path} href={'/' + path} label={tr(label)} icon={path}/>)}</section>)}</nav>
      <div className="sidebar-bottom"><a className="sidebar-app-link" href="/app/dashboard" target="_blank" rel="noopener noreferrer"><AdminIcon name="deposit-wallets"/> {tr('Ir a la app')}</a><form action="/admin/session/logout" method="post"><input type="hidden" name="_csrf" value={csrf}/><button type="submit" className="sidebar-logout"><AdminIcon name="logout"/> {tr('Cerrar sesión')}</button></form></div>
    </aside>
    <div className="main"><header className="topbar">
      <button className="mobile-menu" type="button" aria-label={open ? 'Cerrar menú' : 'Abrir menú'} aria-expanded={open} onClick={() => setOpen(v => !v)}><AdminIcon name={open ? 'close' : 'menu'}/></button>
      <div className="topbar-title"><span className="topbar-home">⌂</span><strong>{tr(section === 'user' ? 'Perfil del cliente' : names[section] || 'Panel admin')}</strong></div>
      <div className="topbar-tools"><label className="topbar-language" aria-label="Idioma del menú"><select aria-label="Idioma del menú" value={language} onChange={event=>{const next=event.target.value as Language;setLanguage(next);localStorage.setItem('tradingweb-admin-language',next)}}><option value="es">ES</option><option value="en">EN</option><option value="pt">PT</option></select></label><Link href="/help" className="topbar-tool" aria-label={tr('Centro de ayuda')}><AdminIcon name="help"/></Link><Link href="/notifications" className="topbar-tool" aria-label={tr('Notificaciones')}><AdminIcon name="notifications"/></Link><span className="topbar-role">{tr(role === 'superworker' ? 'SÚPER ADMIN' : 'ADMIN OFICINA')}</span><span className="topbar-user">{fullName}</span></div>
    </header><main className="content">{children}</main></div>
  </div>;
}
