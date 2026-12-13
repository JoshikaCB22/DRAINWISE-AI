import Analytics from './Analytics'
import {inspectionReport} from './inspectionReport.mjs'
import InspectionReport from './InspectionReport'
import React,{useEffect,useState} from 'react'

async function request(path='',body){
 const res=await fetch('/api/inspections'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
 const data=await res.json()
 if(!res.ok)throw Error(typeof data.detail==='string'?data.detail:'Check the date, findings and evidence link.')
 return data
}

function Schedule({data,row}){
 if(!data.officers.length)return <p>Create or enable a municipal officer under Administration to assign work.</p>
 return <>
  <label>Officer<select name="officer" required defaultValue={data.officers.includes(row?.officer)?row.officer:''}>
   <option value="">Select officer</option>{data.officers.map(name=><option key={name}>{name}</option>)}
  </select></label>
  <label>Due date (IST)<input required name="due" type="date" min={data.today} defaultValue={row?.due||data.today}/></label>
  <button>{row?'Save new assignment':'Assign inspection'}</button>
 </>
}

export default function Orders({target,user,street,go}){
 const [scope,selectScope]=useState(null)
 const queue=React.useRef(null)
 function drill(group,status){
  selectScope(group)
  choose(status)
  queue.current.scrollIntoView({block:'start'})
 }
 const admin=user.role==='admin'
 const [data,set]=useState(null),[busy,lock]=useState(false),[note,say]=useState(''),[filter,choose]=useState(target?'all':'open')
 async function run(path,body){
  lock(true);say('')
  try{
   if(body){
    await request(path,body)
    window.dispatchEvent(new Event('inspection-change'))
    say('Saved.')
    if(!path){choose('open');selectScope(null)}
   }
   set(await request())
  }catch(e){say(e.message)}
  finally{lock(false)}
 }
 useEffect(()=>{run()},[])
 function submit(path,extra){
  return e=>{e.preventDefault();run(path,{...Object.fromEntries(new FormData(e.currentTarget)),...extra})}
 }
 const found=data?.rows.some(r=>r.id===target)
 useEffect(()=>{
  if(target&&found)document.getElementById('order-'+target)?.scrollIntoView({block:'center'})
 },[target,found])
 const report=data&&inspectionReport(data,scope,filter)
 const rows=report?.rows
 return <section className="orders">
  <div className="line"><h2>{admin?'All inspections':'My inspections'} · all areas</h2>
   <button disabled={busy} onClick={()=>run()}>Refresh inspections</button></div>
  <p role="status">{note}</p>
  {target&&data&&!found&&<p>This inspection is no longer available to your account.</p>}
  {data&&<fieldset disabled={busy}>
   {admin&&<div className="evidence">
    <div className="line"><b>{street?street.id+' · '+(street.properties.name||'Unnamed road'):'Select a road to assign an inspection.'}</b>
    <button onClick={()=>go('Map')}>Choose on map</button></div>
    {street&&(data.rows.some(r=>r.segment===street.id&&!r.closed)?<p>Already assigned. See open inspections.</p>:
     <form onSubmit={submit('',{segment:street.id,snapshot:street.properties.snapshot})}><Schedule data={data}/></form>)}
   </div>}
   <Analytics data={data} admin={admin} drill={drill}/>
   <div className="line" ref={queue}>
    <h3>Queue · {scope?.name||'All areas'} · {rows.length}</h3>
    {scope&&<button onClick={()=>selectScope(null)}>Clear group</button>}
    <select aria-label="Inspection status" value={filter} onChange={e=>choose(e.target.value)}>
     {['open','overdue','assigned','in progress','completed','cancelled','all'].map(f=><option key={f} value={f}>{f==='all'?'All statuses':f[0].toUpperCase()+f.slice(1)}</option>)}
    </select></div>
   <InspectionReport report={report} user={user}/>
   {!rows.length&&<p>No matching inspections.</p>}
   {rows.map(r=>{
    const [lng,lat]=r.geometry.coordinates[0]
    const action='/'+r.id+'/action'
    return <div id={'order-'+r.id} className={r.id===target?'evidence fromAlert':'evidence'} key={r.id+'-'+r.version}>
     <div className="line"><b>#{r.id} · {r.segment} · {r.road||'Unnamed road'}</b><strong>{r.status}</strong></div>
     <p>{r.officer} · Due {r.due} IST {r.overdue&&<strong className="warning">Overdue</strong>}</p>
     <small>Assigned by {r.assigned_by} · <a target="_blank" rel="noreferrer" href={'https://www.openstreetmap.org/?mlat='+lat+'&mlon='+lng+'#map=18/'+lat+'/'+lng}>View segment start</a> · Snapshot {r.snapshot}</small>
     {r.started&&<p>Started {r.started.slice(0,16).replace('T',' ')} IST</p>}
     {r.closed?<><p>Closed {r.closed.slice(0,16).replace('T',' ')} IST · {r.notes}</p>
       {r.evidence&&<a href={r.evidence} target="_blank" rel="noreferrer">View completion evidence</a>}</>:
      admin?<details><summary>Reassign or cancel</summary>
       <p>Saving a new assignment resets progress and requires the officer to start again.</p>
       <form onSubmit={submit('/'+r.id+'/schedule',{version:r.version})}><Schedule data={data} row={r}/></form>
       <form onSubmit={submit(action,{action:'cancel',version:r.version})}><label>Cancellation reason<input required name="notes" maxLength="1500"/></label><button>Cancel inspection</button></form>
      </details>:r.status==='assigned'?<button onClick={()=>run(action,{action:'start',version:r.version})}>Start inspection</button>:
       <form onSubmit={submit(action,{action:'complete',version:r.version})}>
        <label>Findings<textarea name="notes" required maxLength="1500"/></label>
        <label>Evidence link<input type="url" placeholder="https://" required name="evidence"/></label>
        <button>Complete inspection</button>
       </form>}
    </div>
   })}
  </fieldset>}
 </section>
}
