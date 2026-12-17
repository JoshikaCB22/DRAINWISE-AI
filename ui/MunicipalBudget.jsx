import {downloadActionPlan} from './actionPlan.mjs'
import React from 'react'
import Decisions from './Decisions'
import {allocate} from './municipal.mjs'

const money=n=>'₹'+n.toLocaleString('en-IN')
const volume=n=>n>0&&n<.01?'<0.01':n.toLocaleString('en-IN',{maximumFractionDigits:2})

export default function MunicipalBudget({ranking,feeds,profiles,municipal,board,network,areas,area}){
 const {amount,edit,open}=municipal
 const valid=amount!==''&&Number.isSafeInteger(+amount)&&+amount>=0
 const plan=valid?allocate(ranking,feeds,profiles,+amount):null
 return <section className="municipal" aria-label="Shared budget planner">
  <h3>Shared budget · Six-hour simulation</h3>
  <p>Minimize total excess runoff across all three areas with one budget. Uses current drain settings, including unsaved changes.</p>
  <label>Municipal budget (₹)
   <input type="number" min="0" step="1" value={amount} onChange={e=>edit(e.target.value)}/>
  </label>
  <div role="status">
   {!valid?<p>Enter a non-negative whole rupee amount.</p>:!plan?
    <p>Allocation paused until all three areas have matching forecast hours.</p>:<>
    <p><b>{money(plan.cost)} allocated · {money(plan.remaining)} unspent</b></p>
    <p>{volume(plan.before)} → {volume(plan.volume)} m³ excess · {volume(plan.saved)} m³ avoided</p>
    {!plan.cost&&<p>{plan.before?'No affordable option reduces simulated excess.':'No simulated excess to reduce.'}</p>}
    {!board&&<div className="allocations">{plan.rows.map(r=><div key={r.area}>
     <b>{r.area}</b><strong>{money(r.cost)}</strong>
     <div>{r.name}</div>
     <small>Excess · {volume(r.before)} → {volume(r.volume)} m³</small>
    </div>)}</div>}
    {plan.ties>1&&<p>Showing one of {plan.ties} equally effective plans at this cost.</p>}
   </>}
  </div>
  {plan&&<details>
   <summary>Repair priorities and next budget increase</summary>
   {plan.priorities.length>0&&<>
    <p>Funded repairs ranked by simulated excess avoided per ₹1,000. The planner maximises total reduction across all three areas.</p>
    <ol>{plan.priorities.map(r=><li key={r.area}>
     <b>{r.area} · {r.name}</b>
     <p>{volume(r.rate)} m³ per ₹1,000 · {volume(r.saved)} m³ avoided for {money(r.cost)}</p>
    </li>)}</ol>
   </>}
   {plan.upgrade?<><p>Another {money(plan.upgrade.extra)} is the smallest increase that improves the plan. Reallocating the budget could avoid an additional {volume(plan.upgrade.saved)} m³.</p>
    <button type="button" onClick={()=>edit(String(plan.upgrade.budget))}>Try {money(plan.upgrade.budget)} budget</button>
   </>:<p>More spending on the listed repairs cannot further reduce simulated excess.</p>}
  </details>}
  {board?<Decisions areas={areas} selected={area} network={network} open={open} ranking={ranking} plan={plan}>
   {leads=><Downloads inputs={{plan,ranking,feeds,profiles,leads}}/>}
  </Decisions>:plan&&<Downloads inputs={{plan,ranking,feeds,profiles}}/>}
  <details><summary>Costs and assumptions</summary>
   <p>Cleaning (₹5,000) halves blockage. Desilting (₹12,000) removes 90% of blockage. Either can be combined with a ₹40,000 upgrade adding 0.10 m³/s before blockage.</p>
   <p>All 216 combinations include the option of doing nothing in each area. Equal reductions favour lower cost. This illustration assumes immediate improvements and independent drains. It excludes the overlapping 15-minute estimate. Local costs, feasibility and flood impacts require field checks.</p>
  </details>
 </section>
}

function Downloads({inputs}){
 return <div className="line">
  {["html","csv"].map(format=><button key={format} onClick={()=>downloadActionPlan(format,inputs)}>
   {format==="html"?"Download printable action plan":"Download action plan CSV"}</button>)}
 </div>
}
