import AdminIcon from './AdminIcon';
type Rank = {
  staff_id:number; full_name:string; email:string; resources_processed:number;
  tickets_closed:number; decisions:number; quality_percent:number|null; score:number;
};
type Data = {office:{id:number;name:string};from:string;to:string;items:Rank[]};
type Office = {id:number;name:string};
const displayDate=(value:string)=>new Date(`${value}T12:00:00Z`).toLocaleDateString('es-CO',{day:'2-digit',month:'2-digit',year:'numeric',timeZone:'UTC'});
export default function OfficeRanking({data,offices,canChooseOffice}:{data:Data;offices:Office[];canChooseOffice:boolean}){
 return <div className="office-ranking">
  <header className="office-ranking-hero"><div className="office-ranking-title"><AdminIcon name="ranking" size={36}/><div><h1>Ranking oficina · {data.office.name}</h1><p>Comparativa interna de SuperWorkers de la misma oficina. Solo visible para staff; no afecta comisiones automáticas.</p></div></div></header>
  <section className="card office-ranking-card"><div className="office-ranking-top"><div><h2><AdminIcon name="users" size={20}/> Equipo</h2><p>Periodo del <strong>{displayDate(data.from)}</strong> al <strong>{displayDate(data.to)}</strong>.</p></div><form action="/admin/ranking" method="get" className="office-ranking-filters">{canChooseOffice&&<label>OFICINA<select name="office_id" defaultValue={data.office.id}>{offices.map(o=><option key={o.id} value={o.id}>{o.name}</option>)}</select></label>}<label>DESDE<input name="from" type="date" defaultValue={data.from} max={data.to}/></label><label>HASTA<input name="to" type="date" defaultValue={data.to} min={data.from}/></label><button type="submit">Filtrar</button><a href="/admin/ranking" className="office-ranking-clear">Limpiar</a></form></div>
   <div className="office-ranking-explainer"><p>✓ <strong>Recursos procesados:</strong> depósitos, retiros y swaps aprobados.</p><p>◉ <strong>Tickets cerrados:</strong> tickets respondidos o cerrados por el equipo.</p><p>★ <strong>Calidad:</strong> % de aprobaciones frente a rechazos en pagos, swaps y KYC (mín. 3 decisiones).</p></div>
   <div className="table-wrap"><table className="office-ranking-table"><thead><tr><th>#</th><th>SUPERWORKER</th><th>RECURSOS</th><th>TICKETS</th><th>CALIDAD</th><th>DECISIONES</th></tr></thead><tbody>{data.items.map((row,index)=><tr key={row.staff_id}><td className="office-ranking-position">{index===0?'🥇':index===1?'🥈':index===2?'🥉':index+1}</td><td><strong>{row.full_name}</strong><small>{row.email}</small></td><td><strong>{row.resources_processed}</strong></td><td><strong>{row.tickets_closed}</strong></td><td><strong>{row.quality_percent===null?'—':`${row.quality_percent}%`}</strong></td><td>{row.decisions}</td></tr>)}</tbody></table>{!data.items.length&&<div className="empty">No hay miembros de equipo en esta oficina.</div>}</div>
   <p className="office-ranking-footnote">ⓘ El orden general combina recursos, tickets y calidad para facilitar la lectura; usa las columnas para comparar un eje concreto.</p>
  </section>
 </div>;
}
