import React,{useEffect,useState} from 'react'
import './quality.css'

function Coverage({cells}){
 const [area,setArea]=useState('')
 if(!cells?.length)return <p role="status">Coverage unavailable. Check the historical event database.</p>
 const known=cells.filter(c=>c.event)
 if(!known.length)return <p>No registered storm windows.</p>
 const areas=[...new Set(known.map(c=>c.area))]
 const shown=known.filter(c=>!area||c.area===area)
 const gap=shown.filter(c=>!c.dry||!c.flooded).length
 return <>
  <div className="line"><h2>Observation gaps</h2>
   <select value={area} onChange={e=>setArea(e.target.value)} aria-label="Filter coverage by area">
    <option value="">All pilot areas</option>{areas.map(a=><option key={a}>{a}</option>)}
   </select>
  </div>
  <p aria-live="polite">{gap} of {shown.length} area and storm pairs lack one or both outcomes.</p>
  <div className="qcTable" tabIndex={0} role="region" aria-label="Eligible observations">
   <table><thead><tr><th>Area / storm</th><th>Dry</th><th>Flooded</th><th>Missing</th></tr></thead>
    <tbody>{shown.map(c=><tr key={JSON.stringify([c.area,c.event])}>
     <th scope="row">{c.area}<small>{c.event}</small></th>
     <td>{c.dry}</td><td>{c.flooded}</td>
     <td><span className={c.dry&&c.flooded?'qcOk':'qcGap'}>
      {c.dry?(c.flooded?'None':'Flooded'):(c.flooded?'Dry':'Both')}
     </span></td>
    </tr>)}</tbody>
   </table>
  </div>
  <p>Only eligible observations count. Zero means no qualifying record. This filter affects the table only. Training checks use the full split.</p>
 </>
}

function Archive(){
 return <section aria-label="Historical sensor audit">
  <small>ARCHIVE REVIEW · 15 DEC 2026</small>
  <h2>2025 sensor timestamps</h2>
  <strong className="qcGap">One-day discrepancy</strong>
  <p>All 4,412 water-level readings dated 2025 have a timestamp that falls one day later in Indian time than the source date.</p>
  <p>For example, the 12 Veerangal readings dated 2 December have timestamps on 3 December. Confirm the recording convention before matching them to rainfall.</p>
  <p>Regional rain and local water records share 115 source dates. Their measurement hours remain unverified.</p>
  <a href="https://github.com/JoshikaCB22/DRAINWISE-AI/blob/114f7f1540260ad3a919b03914813c8c4f61399d/STORMS_2025.md" target="_blank" rel="noreferrer">Read the archive audit ↗</a>
  <p>This snapshot stays fixed when observations refresh. It does not affect the training checks.</p>
 </section>
}

export default function Quality({go}){
 const [version,reload]=useState(0)
 const [state,set]=useState({})
 useEffect(()=>{
  const controller=new AbortController()
  async function load(){
   try{
    const response=await fetch('/api/observations/quality',{cache:'no-store',signal:controller.signal})
    if(!response.ok)throw Error()
    const data=await response.json()
    if(!controller.signal.aborted)set({data,time:new Date().toLocaleTimeString()})
   }catch{
    if(!controller.signal.aborted)set({error:true})
   }
  }
  load()
  return ()=>controller.abort()
 },[version])
 const {data:d,time,error}=state
 return <div className="qc">
  <div className="line"><p role="status">All pilot areas · {time?'Checked at '+time:error?'Check failed':'Checking observations…'}</p>
   <button disabled={!d&&!error} onClick={()=>{set({});reload(v=>v+1)}}>{error?'Retry':'Refresh observations'}</button>
  </div>
  {error&&<section role="alert">Observation checks unavailable. Retry to see current training readiness.</section>}
  {d&&<section>
   <small>AI TRAINING READINESS</small>
   <h2 className={d.ready?'qcOk':'qcGap'}>{d.ready?'Ready for retrospective evaluation':'Training blocked'}</h2>
   <div className="qcStats">{[['Awaiting review',d.pending],['Approved',d.approved],['Eligible',d.eligible],['Excluded',d.approved-d.eligible]].map(([label,n])=>
    <div key={label}><b>{n}</b>{label}</div>)}</div>
   {d.blockers.map(reason=><p key={reason}>{reason}</p>)}
   {Object.entries(d.exclusions).map(([reason,n])=><p key={reason}>{n} excluded · {reason}</p>)}
   <p>Training uses {d.train.events} earlier storms. At least two are required. Both training and testing need dry and flooded records on separate roads.</p>
   {d.held_event&&<p>Test storm · {d.held_event}. Earlier observations withheld for shared roads · {d.withheld}.</p>}
   <button onClick={()=>go('Observations')}>Review observations →</button>
   <p>Passing these checks does not establish forecast accuracy.</p>
  </section>}
  <div className="qcColumns">{d&&<section><Coverage cells={d.matrix}/></section>}<Archive/></div>
 </div>
}
