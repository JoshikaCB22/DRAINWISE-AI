import React,{useEffect,useRef,useState} from 'react'

const labels={assigned:'New assignment',tomorrow:'Due tomorrow',today:'Due today',overdue:'Overdue',completed:'Completed'}

export function useNotices(enabled,page){
 const [items,set]=useState([]),[error,fail]=useState(''),[busy,lock]=useState(false)
 const latest=useRef(0)
 async function refresh(keys){
  const version=++latest.current
  lock(true)
  try{
   const res=await fetch('/api/inspections/notifications'+(keys?'/read':''),keys?
    {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({keys})}:{cache:'no-store'})
   if(version!==latest.current)return
   if(res.status===401||res.status===403)set([])
   if(!res.ok)throw Error(res.status===409?'Notifications changed. Refresh to update.':'Could not update notifications. Refresh or sign in again.')
   const data=await res.json()
   if(version===latest.current){set(data);fail('')}
  }catch(e){if(version===latest.current)fail(e.message)}
  finally{if(version===latest.current)lock(false)}
 }
 useEffect(()=>{
  if(!enabled)return
  refresh()
  const tick=()=>{if(!document.hidden)refresh()}
  const timer=setInterval(tick,60000)
  window.addEventListener('inspection-change',tick)
  document.addEventListener('visibilitychange',tick)
  return ()=>{clearInterval(timer);window.removeEventListener('inspection-change',tick);document.removeEventListener('visibilitychange',tick)}
 },[enabled,page])
 return {items,error,busy,refresh,unread:items.filter(i=>!i.read).map(i=>i.key)}
}

export default function Notifications({feed,open}){
 const [filter,choose]=useState('all')
 const {items,error,busy,refresh,unread}=feed
 const rows=items.filter(i=>filter==='all'||(filter==='unread'?!i.read:i.kind===filter))
 return <section className="notices">
  <div className="line"><h2>{unread.length} unread · all areas</h2>
   <button disabled={busy} onClick={()=>refresh()}>Refresh alerts</button>
   <button disabled={busy||!unread.length} onClick={()=>refresh(unread)}>Mark all read</button></div>
  <p>Deadlines follow India time. Alerts update every minute while the dashboard is visible. Marking an alert read leaves the inspection unchanged.</p>
  <select aria-label="Notification filter" value={filter} onChange={e=>choose(e.target.value)}>
   <option value="all">All alerts</option><option value="unread">Unread</option>
   {Object.entries(labels).map(([key,label])=><option key={key} value={key}>{label}</option>)}
  </select>
  <p role="status">{error||(busy?'Updating…':!rows.length?'No matching alerts.':'')}</p>
  {rows.map(i=><div className="notice" key={i.key} data-read={i.read}>
   <div className="line"><b>{labels[i.kind]} · #{i.id}</b>{!i.read&&<strong>Unread</strong>}</div>
   <p>{i.segment} · {i.officer} · {i.closed?'Closed '+i.closed.slice(0,10):'Due '+i.due} IST</p>
   <div className="actions"><button onClick={()=>open(i.id)}>Open inspection</button>
    {!i.read&&<button disabled={busy} onClick={()=>refresh([i.key])}>Mark read</button>}</div>
  </div>)}
 </section>
}
