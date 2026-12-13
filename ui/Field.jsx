import Historical from './Historical'
import EvidenceMatrix from './EvidenceMatrix'
import React,{useState,useEffect} from 'react'

const base='/api/observations'
async function request(path='',body){
 const res=await fetch(base+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'})
 if(!res.ok){
  const {detail}=await res.json()
  throw Error(typeof detail==='string'?detail:detail[0].msg)
 }
 return res
}

async function encode(file){
 if(!file.size)return null
 if(file.size>5000000)throw Error('Choose a photo under 5 MB.')
 return new Promise((resolve,reject)=>{
  const reader=new FileReader()
  reader.onload=()=>resolve(reader.result.split(',')[1])
  reader.onerror=()=>reject(Error('Photo could not be read.'))
  reader.readAsDataURL(file)
 })
}

function CsvImport({street,onSaved,busy}){
 const [batch,set]=useState(null),[note,say]=useState(''),[working,lock]=useState(false)
 const header='segment_id,snapshot,observed_utc,outcome,source_url,depth_cm\r\n'
 const template=header+(street?street.id+','+street.properties.snapshot+',,,,\r\n':'')
 async function check(file){
  const commit=!file
  lock(true);say('')
  if(file)set(null)
  try{
   if(file?.size>1000000)throw Error('Use a CSV under 1 MB.')
   const content=file?new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer()):batch.content
   const result=await (await request('/import',{content,commit})).json()
   if(result.saved){
    set(null)
    say(result.saved+(result.saved===1?' observation':' observations')+' saved for review.')
    await onSaved()
   }else set({...result,content})
  }catch(e){say(e.message)}
  finally{lock(false)}
 }
 return <details className="csvImport">
  <summary>Import historical observations from CSV</summary>
  <p>Choose a road above to include its ID and snapshot in the template. Use dry or flooded, an HTTPS evidence link and the actual time with zone, e.g. 2023-12-04T08:30:00+05:30. Depth is optional.</p>
  <a download="observations-template.csv" href={'data:text/csv;charset=utf-8,'+encodeURIComponent(template)}>Download CSV template</a>
  <label>Preview CSV · up to 500 rows, 1 MB<input type="file" accept=".csv,text/csv" disabled={busy||working}
   onChange={e=>{const file=e.target.files[0];e.target.value='';if(file)check(file)}}/></label>
  <p role="status">{working?'Checking file…':note}</p>
  {batch&&<>
   <p>{batch.preview.length} valid · {batch.errors.length} errors · Nothing saved yet.</p>
   <div className="csvRows">
    {batch.errors.map(([n,msg])=><p key={n}>Row {n} · {msg}</p>)}
    {batch.preview.map(r=><p key={r.segment_id+r.time}>{r.segment_id} · {r.time} · {r.outcome} {r.depth!=null&&r.depth+' cm'} · {r.url}</p>)}
   </div>
   {batch.errors.length?<p>Correct the file and select it again.</p>:<button disabled={busy||working} onClick={()=>check(null)}>Import {batch.preview.length} for review</button>}
   <button disabled={working} onClick={()=>set(null)}>Cancel preview</button>
  </>}
 </details>
}

function CollectionPlan({plan}){
 if(!plan)return <p>Load the event database to check evidence gaps.</p>
 if(plan.extra_events)return <p>Load {plan.extra_events} more distinct rain event(s) before planning a three-event split.</p>
 const {target,proposed,training,testing,missing_events,available,minimum}=plan
 if(!minimum)return <p>Both sets cover the required events and conditions. Check any remaining blockers above.</p>
 return <div className="evidence" aria-label="Evidence gaps" role="region">
  <h3>Missing verified observations</h3>
  <p><b>At least {minimum} more eligible {minimum===1?'observation':'observations'}</b> for this plan across all areas.</p>
  {proposed&&<p>Proposed test event · {target}. This assumes new test roads are distinct from earlier roads. The current split above stays unchanged.</p>}
  <ul>
   {!!missing_events&&<li>Cover {missing_events} more distinct earlier {missing_events===1?'event':'events'} from {available.join(', ')}.</li>}
   {!!training.length&&<li>Training needs one confirmed observation of each missing condition — {training.join(' and ')}.</li>}
   {!!testing.length&&<li>Testing in {target} needs one confirmed observation of each missing condition — {testing.join(' and ')}.</li>}
  </ul>
  <small>One observation can cover both an event and a condition. Keep training and test roads separate. Refresh after reviews. These minimums do not establish accuracy.</small>
 </div>
}

function Readiness({data,select}){
 if(!data)return null
 const {ready,approved,eligible,pending,train,test,held_event,withheld,blockers,exclusions}=data
 return <section className="readiness" aria-label="ML training readiness">
  <h2>ML training readiness</h2>
  <strong>{ready?'Ready for retrospective evaluation':'Training blocked'}</strong>
  <p>{pending} awaiting review · {approved} approved · {eligible} eligible · {approved-eligible} excluded</p>
  {blockers.map(reason=><p key={reason}>{reason}</p>)}
  <table><thead><tr><th>Dataset</th><th>Events</th><th>Dry</th><th>Flooded</th></tr></thead>
   <tbody>{[['Training',train],['Latest event',test]].map(([name,g])=>
    <tr key={name}><th scope="row">{name}</th><td>{g.events}</td><td>{g.dry}</td><td>{g.flooded}</td></tr>)}</tbody>
  </table>
  <p>Training needs at least two earlier events. Both sets need dry and flooded observations.
   {held_event&&<> Testing uses <b>{held_event}</b>. We withheld {withheld} earlier observations on roads also used for testing.</>}</p>
  {approved>eligible&&<details><summary>Why records were excluded</summary>
   {Object.entries(exclusions).map(([reason,n])=><p key={reason}>{n} · {reason}</p>)}</details>}
  <CollectionPlan plan={data.collection}/>
  <EvidenceMatrix cells={data.matrix} select={select}/>
  <small>All pilot areas · Checks only. No model runs automatically.</small>
 </section>
}

export default function Field({map,road,setRoad,user,area,inspect}){
 const [rows,update]=useState([]),[note,say]=useState(''),[busy,lock]=useState(false)
 const [group,selectGroup]=useState(null)
 const queue=React.useRef(null)
 const [filter,choose]=useState('open')
 const street=map.roads.find(f=>f.id===road)
 const [report,setReport]=useState(null)
 async function refresh(){
  setReport(null)
  if(user.role==='investigator'){update(await (await request()).json());return}
  const data=await (await request('/review-queue')).json()
  update(data.rows)
  setReport(data.readiness)
 }
 useEffect(()=>{refresh().catch(e=>say(e.message))},[])
 async function run(action){
  lock(true);say('')
  try{const message=await action();await refresh();say(message)}
  catch(e){say(e.message)}
  finally{lock(false)}
 }
 function save(e){
  e.preventDefault()
  const form=e.currentTarget,f=new FormData(form)
  run(async()=>{
   await request('',{segment_id:road,snapshot:street.properties.snapshot,observed_utc:f.get('time')+':00+05:30',
    outcome:f.get('outcome'),depth_cm:f.get('depth')===''?null:Number(f.get('depth')),
    source_url:f.get('url')||null,photo:await encode(f.get('photo'))})
   form.reset();selectGroup(null);choose('open')
   return 'Saved for review.'
  })
 }
 function decide(e,r){
  e.preventDefault()
  const f=new FormData(e.currentTarget),action=e.nativeEvent.submitter.value
  run(async()=>{
   const result=await request('/'+r.id+'/review',{action,stage:r.status,geometry_checked:f.has('checked')})
   return 'Record '+r.id+' · '+(await result.json()).status
  })
 }
 async function download(){
  const res=await request('/labels.csv'),link=document.createElement('a')
  link.href=URL.createObjectURL(await res.blob());link.download='verified.csv';link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
  return res.headers.get('X-Excluded')+' approved records excluded by ML checks.'
 }
 const selected=group&&report?.matrix?.find(c=>c.area===group.area&&c.event===group.event)
 const visible=rows.filter(r=>!selected||(r.area===selected.area&&r.event===selected.event)).filter(r=>filter==='all'||(filter==='open'?['pending','reviewed'].includes(r.status):filter===r.status))
 return <section className="field">
  <h2>Field observations</h2>
  <Historical area={area} roads={map.roads} inspect={inspect}/>
  {user.role!=='officer'&&<>
  <p>Select a road on the map or below. Use the actual time in India. Only submit evidence you may share. Avoid identifiable faces and personal information.</p>
  <label>Road segment<select aria-label="Road segment" value={road||''} onChange={e=>setRoad(e.target.value)}>
   <option value="">Choose a segment</option>{map.roads.map(f=><option key={f.id} value={f.id}>{f.properties.name||'Unnamed'} · {f.id}</option>)}
  </select></label>
  {user.role==='admin'&&<CsvImport street={street} busy={busy} onSaved={()=>{selectGroup(null);choose('open');return run(async()=>'Queue refreshed')}}/>}
  {street&&<form key={road} onSubmit={save}>
   <label>Observation time (IST)<input name="time" type="datetime-local" required/></label>
   <label>Condition<select name="outcome" required defaultValue=""><option value="">Choose condition</option><option value="flooded">Flooded</option><option value="dry">Dry</option></select></label>
   <label>Depth in cm (optional)<input type="number" name="depth" min="0" step="any"/></label>
   <label>Evidence URL<input name="url" type="url" placeholder="https://"/></label>
   <label>Photo · JPEG or PNG<input name="photo" type="file" accept="image/jpeg,image/png"/></label>
   <button disabled={busy}>Save observation</button>
  </form>}
  <p>Attach a photo or provide an HTTPS link. Photos stay in the local project database. The ML export requires an HTTPS link, two reviews and an exact UTC hour (half past the hour in IST) covered by the event dataset. Never round an observation time.</p>
  </>}
  <div className="line"><h2>{user.role==='investigator'?'My submissions':'Review queue · all areas'}</h2>
   <div className="actions"><button disabled={busy} onClick={()=>run(async()=>'Queue refreshed')}>Refresh</button>
   {user.role!=='investigator'&&<button disabled={busy} onClick={()=>run(download)}>Export ML labels</button>}</div></div>
  <Readiness data={report} select={c=>{selectGroup(c);choose('all');queue.current.scrollIntoView({block:'start'})}}/>
  <div ref={queue}>
   {selected&&<>
    <div className="line"><b>{selected.event??'Outside events'} · {selected.area} · {selected.total} {selected.total===1?'record':'records'}</b>
     <button onClick={()=>selectGroup(null)}>Clear area and event</button></div>
    {Object.entries(selected.exclusions).map(([why,n])=><p key={why}>{n} excluded · {why}</p>)}
   </>}
  </div>
  <select aria-label="Review status" value={filter} onChange={e=>choose(e.target.value)}>
   <option value="open">Pending either review</option><option value="approved">Approved</option><option value="rejected">Rejected</option><option value="all">All records</option>
  </select>
  <p role="status">{note}</p>
  {!visible.length&&<p>No matching records.</p>}
  {visible.map(r=><div className="evidence" key={r.id+r.status}>
   <b>#{r.id} · {r.segment_id} · {r.outcome} · {r.status}</b>
   {r.status==='approved'&&<p><strong>{r.eligible?'Eligible for ML export':'Excluded from ML export'}</strong> · {r.eligibility}</p>}
   <p>{new Date(r.observed_utc).toLocaleString('en-GB',{timeZone:'Asia/Kolkata'})} IST · Depth {r.depth_cm==null?'unknown':r.depth_cm+' cm'} · Map snapshot {r.snapshot}</p>
   <a target="_blank" rel="noreferrer" href={'https://www.openstreetmap.org/way/'+r.segment_id.split('/')[1]}>OSM way</a>
   {r.source_url&&<> · <a target="_blank" rel="noreferrer" href={r.source_url}>Evidence source</a></>}
   {!!r.has_photo&&<img loading="lazy" alt="Observation evidence" src={base+'/'+r.id+'/photo'}/>}
   {r.reviewer&&<p>First review · {r.reviewer} {r.independent_verifier&&' · Second review · '+r.independent_verifier}</p>}
   <p>{r.submitted_by?'Submitted by '+r.submitted_by:'Legacy entry · read only'}</p>
   {user.role!=='investigator'&&r.submitted_by&&user.name!==r.submitted_by&&user.name!==r.reviewer&&['pending','reviewed'].includes(r.status)&&<form onSubmit={e=>decide(e,r)}>
    <b>Review as {user.name}</b>
    <label><input type="checkbox" name="checked"/> I checked the evidence, time, outcome and historical road geometry.</label>
    <div className="actions"><button disabled={busy} value="approve">{r.status==='pending'?'Confirm review':'Approve'}</button>
    <button disabled={busy} value="reject">Reject</button></div></form>}
  </div>)}
 </section>
}
