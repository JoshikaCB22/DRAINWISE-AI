import {downloadPlan} from './planReport.mjs'
import React,{useEffect,useState} from 'react'

const money=n=>'₹'+n.toLocaleString('en-IN')
const volume=n=>n>0&&n<.01?'<0.01':n.toLocaleString('en-IN',{maximumFractionDigits:2})

export default function Planner({scenario}){
 const [preview,compare]=useState('')
 const [budget,setBudget]=useState('20000')
 const [target,setTarget]=useState(80)
 const [result,setResult]=useState(null)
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
    if(!controller.signal.aborted)setResult({body,data})
   }catch{
    if(!controller.signal.aborted)setResult({body,error:true})
   }
  },200)
  return ()=>{clearTimeout(timer);controller.abort()}
 },[body,valid])
 const data=result?.body===body?result.data:null
 const best=data?.options[data.selected]
 return <div className="planner">
  <h2>Minimum-cost intervention</h2>
  <p>Use the drain settings above. All prices and effects are illustrative. The target applies to excess runoff volume.</p>
  <div className="planInputs">
   <label>Budget (₹)<input type="number" min="0" max="10000000" step="1" value={budget} onChange={e=>setBudget(e.target.value)}/></label>
   <label>Target reduction · {target}%<input aria-label="Target reduction" type="range" min="0" max="100" value={target} onChange={e=>setTarget(+e.target.value)}/></label>
  </div>
  <div role="status">{!valid?'Enter a whole rupee amount from ₹0 to ₹1,00,00,000.':
   result?.body===body&&result.error?'Optimizer unavailable. Check the server and dependencies.':
   !data?'Comparing options…':best?
    <div className="choice"><b>{best.name} · {money(best.cost)}</b> · Excess runoff changes from {volume(data.options[0].volume)} to {volume(best.volume)} m³. Budget left {money(+budget-best.cost)}.</div>:
    <div className="warning">{data.minimum==null?'No option can reach this target, even with a larger budget.':
    'Minimum cost '+money(data.minimum)+'. Budget shortfall '+money(data.minimum-budget)+'.'}</div>}</div>
  {valid&&data&&<Comparison scenario={scenario} data={data} budget={+budget} target={target} preview={preview} compare={compare}/>}
  {valid&&data&&<table><thead><tr><th>Option</th><th>Cost</th><th>Excess m³</th><th>Result</th></tr></thead>
   <tbody>{data.options.map((p,i)=><tr key={p.name} className={i===data.selected?'chosen':''}>
    <td>{p.name}</td><td>{money(p.cost)}</td><td>{volume(p.volume)}</td>
    <td>{!p.meets?'Below target':p.cost>budget?'Over budget':i===data.selected?'Lowest cost':'Meets target'}</td>
   </tr>)}</tbody></table>}
  <p>Cleaning halves existing blockage. Desilting removes 90% of it. Choose at most one. An upgrade adds 0.10 m³/s before blockage is applied. These assumptions need field validation.</p>
 </div>
}

function Comparison({scenario,data,budget,target,preview,compare}){
 const before=data.options[0]
 const automatic=data.selected>0?data.selected:1
 const after=data.options[preview===''?automatic:Number(preview)]
 const saved=before.volume-after.volume
 const reduction=before.volume?100*saved/before.volume:null
 const difference=budget-after.cost
 return <section className="impact" aria-label="Before and after drainage improvements">
  <h3>Before and after</h3>
  <div className="line" style={{flexWrap:"wrap",gap:8,marginBottom:16}}>
   {["html","csv"].map(format=><button className="jump" key={format} onClick={()=>downloadPlan(format,{...scenario,budget,target},data,after)}>
    {format==="html"?"Download printable report":"Download CSV"}</button>)}
  </div>
  <label>Preview an intervention
   <select value={preview} onChange={e=>compare(e.target.value)}>
    <option value="">Automatic · {data.options[automatic].name}</option>
    {data.options.slice(1).map((p,i)=><option key={p.name} value={i+1}>{p.name}</option>)}
   </select>
  </label>
  <div aria-live="polite">
   <div className="impactPair">{[before,after].map((p,i)=>
    <div key={i}>
     <small>{i?'AFTER':'BEFORE'} · {p.name}</small>
     <strong>{volume(p.volume)} m³</strong>
     <span>Excess runoff</span>
     <div className="impactTrack" aria-hidden="true"><div style={{width:(before.volume?p.volume/before.volume*100:0)+'%'}}/></div>
     <div>{p.blockage}% blocked</div>
     <div>{p.available} m³/s available</div>
     <b>{money(p.cost)}</b>
    </div>)}</div>
   <p><strong>{reduction===null?'No baseline excess to reduce':saved===0?'No reduction in excess runoff':
    volume(saved)+' m³ less excess runoff · '+volume(reduction)+'% reduction'}</strong></p>
   <div>{reduction!==null&&(after.meets?'Meets '+target+'% target · ':'Below '+target+'% target · ')}
    {money(Math.abs(difference))}{difference<0?' over budget':' remaining'}</div>
  </div>
  <p>Rainfall and catchment stay fixed. Previewing an option leaves the optimizer’s choice unchanged. Excess runoff is a simulated volume. It cannot tell you the flood depth on a street.</p>
 </section>
}
