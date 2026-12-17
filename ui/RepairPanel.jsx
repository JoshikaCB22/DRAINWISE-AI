import {downloadPlan} from './planReport.mjs'
import React,{useEffect,useState} from 'react'
import {repairChoices} from './repairChoices.mjs'
import './repairPanel.css'

const money=x=>'₹'+x.toLocaleString('en-IN')
const fmt=x=>x>0&&x<.001?'<0.001':x.toLocaleString('en-IN',{maximumFractionDigits:3})

function RunoffComparison({before,after}){
 const scale=Math.max(before,after)
 const difference=before-after
 const percent=before?Math.abs(difference)/before*100:null
 return <figure className="runoffComparison">
  <figcaption>Simulated excess runoff</figcaption>
  {[['Before',before],['After',after]].map(([label,value])=>
   <div key={label}>
    <div className="runoffLabel"><span>{label}</span><b>{fmt(value)} m³</b></div>
    <div className="runoffTrack" aria-hidden="true">
     <div style={{width:(scale?100*value/scale:0)+'%'}}/>
    </div>
   </div>
  )}
  <p>{!scale?'No excess in either simulation.':!difference?'No change in excess runoff.':
   <>{fmt(Math.abs(difference))} m³ {difference>0?'less':'more'} excess
    {percent!==null&&<> ({fmt(percent)}%)</>}</>}</p>
 </figure>
}

function Results({data,budget,scenario,target}){
 const [preview,select]=useState('')
 const {choices,pick,shortfall}=repairChoices(data,budget)
 const shown=preview===''?pick:choices[Number(preview)]
 return <>
  <div role="status" className="repairPick">
   <small>{data.selected==null?'Best affordable result · target missed':'Lowest cost meeting target'}</small>
   <strong>{pick.name} · {money(pick.cost)}</strong>
   <p>{fmt(pick.saved)} m³ less excess · {money(pick.remaining)} left</p>
   {shortfall===null?<p>No listed option reaches this target even with more funding.</p>:
    shortfall>0?<p>Another {money(shortfall)} would fund the lowest-cost option meeting the target.</p>:null}
   {budget>0&&<progress aria-label="Recommended budget used" value={pick.cost} max={budget}/>}
  </div>
  <label>Compare a repair
   <select value={preview} onChange={e=>select(e.target.value)}>
    <option value="">Follow recommendation</option>
    {choices.map(p=><option key={p.index} value={p.index}>{p.name} · {money(p.cost)}</option>)}
   </select>
  </label>
  <div className="repairPreview" aria-live="polite">
   <b>{shown.name}</b>
   <p>{money(shown.cost)} · {money(Math.abs(shown.remaining))} {shown.remaining<0?'over budget':'remaining'}</p>
   <p>Blockage {choices[0].blockage}% → {shown.blockage}%</p>
   <p>Available capacity {fmt(choices[0].available)} → {fmt(shown.available)} m³/s</p>
   <RunoffComparison before={choices[0].volume} after={shown.volume}/>
   <strong>{shown.meets?'Meets reduction target':'Below reduction target'}</strong>
  </div>
  <div className="line">
   {['html','csv'].map(format=><button key={format} type="button"
    onClick={()=>downloadPlan(format,{...scenario,budget,target},data,data.options[shown.index])}>
    {format==='html'?'Download printable report':'Download CSV'}
   </button>)}
  </div>
 </>
}

function Calculator({scenario}){
 const [budget,price]=useState('20000')
 const [target,aim]=useState(80)
 const [result,update]=useState(null)
 const [attempt,retry]=useState(0)
 const valid=budget!==''&&Number.isInteger(+budget)&&+budget>=0&&+budget<=10000000
 const body=JSON.stringify({...scenario,budget:+budget,target})
 useEffect(()=>{
  if(!valid)return
  const controller=new AbortController()
  const timer=setTimeout(async()=>{
   try{
    const response=await fetch('/api/optimize',{method:'POST',headers:{'Content-Type':'application/json'},body,signal:controller.signal})
    if(!response.ok)throw Error()
    const data=await response.json()
    if(!controller.signal.aborted)update({body,data})
   }catch{
    if(!controller.signal.aborted)update({body,error:true})
   }
  },200)
  return ()=>{clearTimeout(timer);controller.abort()}
 },[valid,body,attempt])
 return <>
  <p>Estimate one hypothetical drain over the full storm. Costs and effects need field checks. No funds are committed.</p>
  <label>Repair budget (₹)<input type="number" min="0" max="10000000" step="1" value={budget} onChange={e=>price(e.target.value)}/></label>
  <label>Reduce excess by {target}%<input aria-label="Channel reduction target" type="range" min="0" max="100" value={target} onChange={e=>aim(+e.target.value)}/></label>
  {!valid?<p role="alert">Enter whole rupees from ₹0 to ₹1,00,00,000.</p>:
   result?.body!==body?<p role="status">Comparing repairs…</p>:
   result.error?<p role="alert">Optimizer unavailable. <button onClick={()=>{update(null);retry(n=>n+1)}}>Retry</button></p>:
   <Results scenario={scenario} target={target} budget={+budget} data={result.data}/>}
  <small>Cleaning halves blockage. Desilting removes 90% of blockage. An upgrade adds 0.10 m³/s before blockage. Full clearing above is a separate example.</small>
 </>
}

export default function RepairPanel({scenario}){
 const [open,toggle]=useState(false)
 return <div className="repairPanel">
  <button aria-expanded={open} onClick={()=>toggle(!open)}>{open?'Hide repair options':'Compare repair options'}</button>
  {open&&<Calculator scenario={scenario}/>}
 </div>
}
