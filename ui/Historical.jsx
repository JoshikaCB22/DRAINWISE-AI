import React,{useEffect,useState} from 'react'

export default function Historical({area,roads,inspect}){
 const [open,toggle]=useState(false),[reports,set]=useState(null)
 const [event,choose]=useState(''),[error,fail]=useState('')
 useEffect(()=>{
  if(!open||reports)return
  const controller=new AbortController()
  fail('')
  fetch('/api/observations/historical?area='+encodeURIComponent(area),{signal:controller.signal,cache:'no-store'})
   .then(res=>{if(!res.ok)throw Error('Historical reports unavailable. Close and reopen to retry.')
    return res.json()})
   .then(data=>{if(!controller.signal.aborted)set(data)})
   .catch(e=>{if(!controller.signal.aborted)fail(e.message)})
  return ()=>controller.abort()
 },[open,area,reports])
 const filtered=reports?.filter(r=>!event||r.event===event)
 return <details className="historyPanel" onToggle={e=>toggle(e.currentTarget.open)}>
  <summary>Historical flood reports · {area}</summary>
  <p>Dates show publication in India. Check the source for the exact observation time and location. A road name alone cannot confirm flooding. Missing reports cannot establish dry conditions.</p>
  {error?<p role="alert">{error}</p>:!reports?<p>Loading reports…</p>:<>
   <label>Filter reports by event<select value={event} onChange={e=>choose(e.target.value)}>
    <option value="">All events</option>
    {[...new Set(reports.map(r=>r.event))].map(name=><option key={name}>{name}</option>)}
   </select></label>
   <p>{filtered.length} references · No labels created from reports</p>
   {filtered.map((r,i)=><article key={JSON.stringify([event,i])} className="evidence">
    <b>{r.road||area} · {r.event}</b>
    <p>Published {r.published} · {r.source.startsWith('https://')&&<a href={r.source} target="_blank" rel="noreferrer">Open source ↗</a>}</p>
    {!r.road?'Area only':!r.candidates.length?'No exact road match':
     <details><summary>Inspect possible segments ({r.candidates.length})</summary>
      {r.candidates.map(c=>{
       const match=roads.find(f=>f.id===c.id&&f.properties.snapshot===c.snapshot)
       return <button type="button" key={c.id} disabled={!match} onClick={()=>inspect(match)}>
        {match?'View on map':'Snapshot unavailable'} · {c.id}</button>
      })}
     </details>}
   </article>)}
  </>}
 </details>
}
