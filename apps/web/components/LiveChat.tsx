'use client';

import { useEffect, useState } from 'react';
import ClientActionForm from './ClientActionForm';
import { PanelIcon } from './PanelIcons';

type Message = { id:number; sender_id:number; body:string; created_at:string };

export default function LiveChat({csrf, messages, userId}:{csrf:string;messages:Message[];userId:number}) {
  const [items, setItems] = useState(messages);
  const [connection, setConnection] = useState<'ready'|'error'>('ready');
  useEffect(() => setItems(messages), [messages]);
  useEffect(() => {
    let stopped = false;
    const update = async () => {
      if (document.visibilityState !== 'visible') return;
      try {
        const response = await fetch('/app/backend/chat', {cache:'no-store'});
        if (!response.ok) throw new Error('chat');
        const data = await response.json();
        if (!stopped) { setItems(data.items || []); setConnection('ready'); }
      } catch { if (!stopped) setConnection('error'); }
    };
    const timer = window.setInterval(update, 5000);
    document.addEventListener('visibilitychange', update);
    return () => { stopped = true; window.clearInterval(timer); document.removeEventListener('visibilitychange', update); };
  }, []);
  return <section className="live-chat-card">
    <header><div><h2><PanelIcon name="chat"/> Chat en vivo</h2><p>Los mensajes llegan al equipo de tu oficina. Esto no crea un ticket de soporte.</p></div><span role="status">{connection==='error'?'Sin conexión. Reintentando…':'Conversación disponible · actualización automática'}</span></header>
    <div className="chat-messages" aria-live="polite">
      {items.length ? items.map(message=><article className={message.sender_id===userId?'mine':'staff'} key={message.id}><p>{message.body}</p><small>{new Date(message.created_at).toLocaleString('es-CO')}</small></article>) : <div className="chat-welcome"><PanelIcon name="chat"/><p>Escribe tu primer mensaje para iniciar la conversación con tu oficina.</p></div>}
    </div>
    <ClientActionForm action="chat_message" csrf={csrf} label="Enviar mensaje"><label className="sr-only">Mensaje</label><textarea name="body" placeholder="Escribe tu mensaje..." required maxLength={5000}/><small>Puedes escribir tu consulta; los mensajes llegan al panel de administración.</small></ClientActionForm>
  </section>;
}
