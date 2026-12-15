import React,{useMemo,useState} from 'react'
import {controls,initial} from './scenario.mjs'
import {bands} from './screen.mjs'
import {compareStorms} from './stormCompare.mjs'
import './stormCompare.css'

const number=n=>n.toLocaleString('en-IN',{maximumFractionDigits:2})
const size=n=>n>0&&n<0.01?'< 0.01':number(n)

function Pair({label,a,b,unit}){
 const scale=Math.max(a,b,0.000001)
 return <div className="stormMetric"><b>{label}</b>
  {[a,b].map((n,i)=><div key={i}>
   <span>{i?'Current':'Baseline'}</span>
   <span className="stormTrack"><span style={{width:100*n/scale+'%'}}/></span>
   <strong>{size(n)} {unit}</strong>
  </div>)}
 </div>
}

export default function StormCompare({v,set,area,roads,inspect,active}){
 const [base,pin]=useState(()=>({...initial,intensity:30}))
 const [query,search]=useState('')
 const [limit,show]=useState(6)
 const result=useMemo(()=>active?compareStorms(base,v,roads):null,[active,base,v,roads])
 if(!result)return null
 const {before,after,change,streets}=result
 const matches=streets?.changes.filter(({road})=>
  ((road.properties.name||'Unnamed road')+' '+road.id).toLowerCase().includes(query.trim().toLowerCase()))
 return <section aria-label="Storm comparison" className="scenario stormCompare">
  <div className="line"><h2>Compare storms · {area}</h2>
   <div className="stormActions">
    <button onClick={()=>{pin({...v});search('');show(6)}}>Use current as baseline</button>
    <button onClick={()=>set({...base})}>Restore baseline</button>
   </div>
  </div>
  <p>Move the sliders above to compare with the baseline. The baseline starts at 30 mm/h for one hour and resets when you switch areas or reload.</p>
  <details><summary>Baseline settings · {base.intensity} mm/h × {base.duration} min</summary>
   {controls.map(([key,label,unit])=><p key={key}>{label} · {base[key]} {unit}</p>)}
  </details>
  <div className="stormPairs">
   <Pair label="Total rainfall" a={before.depth} b={after.depth} unit="mm"/>
   <Pair label="Example drain excess" a={before.volume} b={after.volume} unit="m³"/>
   {streets&&<Pair label="Review first · segments" a={streets.before} b={streets.after}/>}
  </div>
  <p role="status">{Math.abs(change)<1e-9?'No change in example excess':size(Math.abs(change))+' m³ '+(change>0?'more':'less')+' excess at the example drain'}.
   {streets&&' '+number(streets.changes.length)+' of '+number(roads.length)+' road segments changed category.'}</p>
  <p>Only rainfall changes the street screen. At 50 mm or more, segments at least 2 m below nearby terrain and over 250 m from mapped channels move to “Review first”. This rule cannot predict flooding, water depth or safety.</p>
  {!streets?<p>Street comparison unavailable. The example drain still works.</p>:<>
   <p>{number(streets.unknown)} segments have incomplete coverage and stay unclassified.</p>
   {!!streets.changes.length&&<>
    <label>Find a changed segment<input type="search" value={query} placeholder="Street name or segment ID"
     onChange={e=>{search(e.target.value);show(6)}}/></label>
    {!matches.length&&<p>No matching changes. Try a shorter search.</p>}
    {matches.slice(0,limit).map(({road,from,to})=>
     <div className="line stormRow" key={road.id}>
      <div><b>{road.properties.name||'Unnamed road'}</b><small>{road.id}</small></div>
      <span>{bands[from][0]} → {bands[to][0]}</span>
      <button aria-label={'Show '+road.id+' on map'} onClick={()=>inspect(road)}>View on map</button>
     </div>)}
    {matches.length>limit&&<button onClick={()=>show(limit+12)}>Show more ({matches.length-limit} remaining)</button>}
   </>}
  </>}
 </section>
}
