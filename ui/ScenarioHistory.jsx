import React,{useEffect,useState} from 'react'
import {controls,simulate} from './scenario.mjs'

const format=n=>n.toLocaleString('en-IN',{maximumFractionDigits:6})
const title=r=>r.name+' · #'+r.id+' · '+new Date(r.saved).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})+' IST'

async function request(path='',options={}){
 const res=await fetch('/api/scenarios'+path,{cache:'no-store',...options})
 if(!res.ok)throw Error(res.status===401?'Sign in again.':'Could not update scenario history. Refresh and try again.')
 return res.json()
}

export default function ScenarioHistory({v,set}){
 const [rows,list]=useState([]),[name,type]=useState(''),[busy,lock]=useState(true)
 const [left,choose]=useState(''),[right,compare]=useState(''),[note,say]=useState('')
 const a=rows.find(r=>String(r.id)===left), b=rows.find(r=>String(r.id)===right)
 useEffect(()=>{
  const controller=new AbortController()
  request('',{signal:controller.signal}).then(data=>{
   list(data)
   if(data.length)choose(String(data[0].id))
  }).catch(e=>{if(!controller.signal.aborted)say(e.message)}).finally(()=>lock(false))
  return ()=>controller.abort()
 },[])
 async function run(action){
  lock(true)
  try{await action()}catch(e){say(e.message)}finally{lock(false)}
 }
 function save(e){
  e.preventDefault()
  run(async()=>{
   const row=await request('',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({name:name.trim(),settings:v})})
   list([row,...rows]);choose(String(row.id));compare('');type('');say('Saved '+row.name+'.')
  })
 }
 function remove(){
  if(!window.confirm('Delete '+a.name+' (#'+a.id+') from your history?'))return
  run(async()=>{
   await request('/'+a.id,{method:'DELETE'})
   const remaining=rows.filter(r=>r.id!==a.id)
   list(remaining);choose(remaining.length?String(remaining[0].id):'');compare('');say('Deleted '+a.name+'.')
  })
 }
 const other=b?.settings??v
 const before=a&&simulate(a.settings), after=simulate(other)
 return <section className="savedRuns readiness" aria-label="Scenario history">
  <h2>Scenario history</h2>
  <p>Save the six simulation settings to your account. Budget and target stay in Optimization.</p>
  <form onSubmit={save}>
   <label>Scenario name<input maxLength={64} required value={name} disabled={busy} placeholder="Evening rain" onChange={e=>type(e.target.value)}/></label>
   <button className="jump" disabled={busy||!name.trim()}>Save current settings</button>
  </form>
  <p role="status">{note}</p>
  {a&&<>
   <div className="runPair">
    <label>Saved baseline<select disabled={busy} value={left} onChange={e=>{choose(e.target.value);if(right===e.target.value)compare('');say('')}}>
     {rows.map(r=><option key={r.id} value={r.id}>{title(r)}</option>)}
    </select></label>
    <label>Compare with<select disabled={busy} value={right} onChange={e=>compare(e.target.value)}>
     <option value="">Current settings</option>
     {rows.filter(r=>r!==a).map(r=><option key={r.id} value={r.id}>{title(r)}</option>)}
    </select></label>
   </div>
   <table><thead><tr><th>Simulation</th><th>{a.name}</th><th>{b?.name??'Current'}</th></tr></thead>
    <tbody>{[...controls.map(([k,label,unit])=>[label+' ('+unit+')',a.settings[k],other[k]]),
     ['Available capacity (m³/s)',before.available,after.available],
     ['Excess runoff (m³)',before.volume,after.volume]].map(([label,x,y])=>
      <tr key={label}><th scope="row">{label}</th><td>{format(x)}</td><td>{format(y)}</td></tr>)}</tbody>
   </table>
   <p><b>{format(Math.abs(after.volume-before.volume))==='0'?'Same excess runoff':
    format(Math.abs(after.volume-before.volume))+' m³ '+(after.volume>before.volume?'more':'less')+' excess runoff than the saved baseline'}</b></p>
   <div className="line">
    <button className="jump" disabled={busy} onClick={()=>{set({...a.settings});compare('');say('Loaded '+a.name+' into Simulation and Optimization.')}}>Load baseline</button>
    <button className="jump" disabled={busy} onClick={remove}>Delete baseline</button>
   </div>
  </>}
 </section>
}
