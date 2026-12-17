import React,{useState,useEffect,useMemo} from 'react'
import {decisionRows,inspectionLead} from './decisions.mjs'
import './decisions.css'

const money=n=>'₹'+n.toLocaleString('en-IN')
const volume=n=>n>0&&n<.01?'<0.01':n.toLocaleString('en-IN',{maximumFractionDigits:2})

function Network({area,current,open,publish}){
 const [lead,show]=useState(null)
 const [retry,refresh]=useState(0)
 useEffect(()=>{
  if(current)return
  const controller=new AbortController()
  async function load(){
   try{
    const response=await fetch('/api/map/'+encodeURIComponent(area),{signal:controller.signal})
    if(!response.ok)throw Error()
    const data=await response.json()
    if(!controller.signal.aborted)show(inspectionLead(data.network))
   }catch{
    if(!controller.signal.aborted)show({error:true})
   }
  }
  load()
  return ()=>controller.abort()
 },[area,current,retry])
 const info=useMemo(()=>current?inspectionLead(current):lead,[current,lead])
 useEffect(()=>{publish(old=>({...old,[area]:info}))},[area,info,publish])
 if(!info)return <p>Checking channel coverage…</p>
 if(info.error)return <p>Channel map unavailable. <button onClick={()=>{show(null);refresh(n=>n+1)}}>Retry map</button></p>
 const {first,count,cuts,ties,peripheral}=info
 return <div className="decisionNetwork">
  <small>INSPECTION LEAD</small>
  {!!peripheral&&<p>Only peripheral channels are mapped.</p>}
  {!count?<p>No mapped channels. Coverage unknown.</p>:<>
   <p>{cuts} of {count} links disconnect mapped nodes if removed.</p>
   {first?<><b>{first.properties.name||first.id}</b>
    <p>{first.properties.separated_pairs} node pairs would lose connectivity.
     {ties>1&&' One of '+ties+' tied links.'}</p></>:<p>No single mapped link disconnects the network.</p>}
  </>}
  <button onClick={()=>open(area,first?.id)}>{first?'Locate link':'Open map'} · {area}</button>
 </div>
}

export default function Decisions({areas,ranking,plan,selected,network,open,children}){
 const [leads,publish]=useState({})
 return <div className="decisionBoard">
  <h3>Area decisions</h3>
  <p>Rank follows simulated six-hour excess before repairs. The shared budget favours the greatest total reduction. Inspection leads use mapped connectivity independently. A lead does not confirm a blockage or identify the site for a repair.</p>
  <div className="decisionGrid">{decisionRows(areas,ranking,plan).map(({area,priority,repair})=>
   <section key={area} aria-label={area+' decision'}>
    <h3>{priority?'#'+priority.rank+' · ':''}{area}</h3>
    <p>{priority?volume(priority.volume)+' m³ before repairs':'Awaiting comparable forecasts'}</p>
    <div className="decisionRepair">
     {repair?<><small>ILLUSTRATIVE ALLOCATION</small>
      <strong>{money(repair.cost)}</strong>
      <b>{repair.name}</b>
      <p>{volume(repair.before-repair.volume)} m³ avoided · {volume(repair.volume)} m³ remaining</p>
      {plan.cost>0&&<progress aria-label={area+' share of allocated funds'} value={repair.cost} max={plan.cost}/>}
     </>:<b>Allocation pending</b>}
    </div>
    <Network publish={publish} area={area} current={selected===area?network:null} open={open}/>
   </section>)}
  </div>
  {plan&&(areas.every(a=>leads[a])?<>
   {areas.some(a=>leads[a].error)&&<p>Unavailable maps will be marked in the report. Retry those maps to include their inspection leads.</p>}
   {children(leads)}
  </>:<p role="status">Preparing inspection locations…</p>)}
 </div>
}
